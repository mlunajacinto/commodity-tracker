# Automotive Commodity Procurement Tracker — Design Spec
**Date:** 2026-04-20
**Target role:** Stellantis Purchasing Student Program (Auburn Hills, MI)

---

## Overview

A Python/Flask tool that monitors LME steel, aluminum, and copper prices against historical baselines and supplier contract escalation rates, generating weekly buy/hold/watch/renegotiate recommendations for direct material cost reduction analysis. Modeled on the analysis Stellantis purchasing teams perform on direct material sourcing.

---

## Architecture

Option 2 (separated modules): Flask routes in `app.py`, all business logic in `engine.py`, all SQLite access in `db.py`. The engine has no Flask dependency — pytest imports it directly, no app context required.

**Project location:** `~/commodity-tracker/` (outside the vault, same convention as study-grader).

```
commodity-tracker/
  app.py                    # Flask routes only
  engine.py                 # moving averages, escalation math, recommendations
  db.py                     # SQLite init + read/write helpers
  seed.py                   # one-time seeder: CSV → prices, JSON → contracts
  templates/
    dashboard.html          # main brief (all 3 metals)
    contracts.html          # add-a-baseline form
  data/
    lme_weekly_prices.csv   # 104 weeks of realistic weekly price data
    seed_contracts.json     # one pre-seeded baseline per metal
  tests/
    test_engine.py          # 13 pytest cases covering all core logic
  .env.example
  requirements.txt
  README.md
  DESIGN.md
```

---

## Data Layer

### SQLite Schema

**`prices` table**
```sql
CREATE TABLE prices (
    id               INTEGER PRIMARY KEY,
    metal            TEXT    NOT NULL,  -- 'steel' | 'aluminum' | 'copper'
    date             TEXT    NOT NULL,  -- ISO date (YYYY-MM-DD)
    price_usd_per_mt REAL    NOT NULL,
    source           TEXT    NOT NULL   -- 'seed' | 'live'
);
CREATE UNIQUE INDEX idx_prices_metal_date ON prices (metal, date);
```

**`contracts` table**
```sql
CREATE TABLE contracts (
    id             INTEGER PRIMARY KEY,
    metal          TEXT    NOT NULL,
    baseline_price REAL    NOT NULL,
    baseline_date  TEXT    NOT NULL,  -- ISO date
    created_at     TEXT    NOT NULL
);
```

No hard deletes on contracts — new entries replace the *effective* baseline (query always uses MAX(id) per metal). History is preserved for audit.

### Data Sources

**Historical depth (seed):** `data/lme_weekly_prices.csv` — 104 weeks (2024-04-01 through 2026-04-14), Monday dates, realistic LME price ranges:
- Steel (HRC): ~$500–700/mt
- Aluminum: ~$2,200–2,700/mt
- Copper: ~$8,000–10,000/mt

**Live weekly refresh:** `yfinance` for copper (HG=F) only. ALI=F (CME aluminum futures) is thinly traded and yfinance returns stale or missing data for it — do not use. For aluminum, use FRED WPU102102 (PPI for Primary Aluminum) as both the escalation index and the live price proxy. This is more defensible anyway: purchasing teams use PPI indices, not CME spot. Steel uses FRED WPU101 the same way. All FRED calls require `FRED_API_KEY` in `.env` (free key).

**Contract escalation index + live price proxy (FRED):**
- Steel: WPU101 (PPI for Iron and Steel) — escalation index and price proxy
- Aluminum: WPU102102 (PPI for Primary Aluminum) — escalation index and price proxy (ALI=F not used)
- Copper escalation index: WPU10220 (PPI for Copper); live price: yfinance HG=F

### Seed Data

`data/seed_contracts.json` — one baseline per metal, pre-loaded on first run so the dashboard is populated without user input:
- Steel: $580/mt locked 2025-04-01
- Aluminum: $2,450/mt locked 2025-10-01
- Copper: $9,200/mt locked 2025-07-01

`seed.py` checks if the `prices` table is empty before loading the CSV (idempotent). `db.init_db()` calls `seed.run()` automatically when it detects an empty `prices` table — so seeding happens on first startup regardless of how the app is launched (`flask run` or `python app.py`). No `before_first_request` hook needed.

---

## Engine Logic (`engine.py`)

Four pure functions. No Flask imports, no I/O. All inputs passed as arguments.

### `calculate_moving_average(prices, window) -> float | None`

- `prices`: list of `(date_str, price_float)` tuples, sorted oldest-first
- Returns mean of the last `window` entries
- Returns `None` if `len(prices) < window` (insufficient history)

### `calculate_escalated_price(baseline_price, baseline_date, current_date, ppi_baseline, ppi_current) -> float`

Applies standard automotive escalation formula:

```
escalated = baseline_price × (ppi_current / ppi_baseline)
```

PPI values are fetched by the caller (from FRED via `db.py`) and passed in. Returns `baseline_price` unchanged when `ppi_baseline == ppi_current` or dates are equal.

### `calculate_contract_delta(current_price, escalated_price) -> float`

```
delta_pct = ((current_price - escalated_price) / escalated_price) × 100
```

Positive = market above what contract escalation predicts (cost exposure). Negative = market below (potential savings opportunity).

### `get_recommendation(delta_pct) -> str`

| Threshold | Signal | Meaning |
|---|---|---|
| `delta ≤ -3.0` | `BUY` | Market cheap vs. contract — accelerate volume |
| `-3.0 < delta ≤ 3.0` | `HOLD` | Market in line with contract escalation |
| `3.0 < delta ≤ 8.0` | `WATCH` | Market elevated — monitor trajectory |
| `delta > 8.0` | `RENEGOTIATE` | Market significantly above contract — escalation clause triggered |

Boundary behavior: `-3.0` maps to `BUY` (inclusive), `3.0` maps to `HOLD` (inclusive on upper side of HOLD range), `8.0` maps to `WATCH` (inclusive on upper side of WATCH range).

### `generate_brief(metal, prices, contract, ppi_series) -> dict`

Assembles the full display dict for one metal:
```python
{
    "metal": str,
    "current_price": float,
    "ma4": float | None,
    "ma12": float | None,
    "escalated_price": float | None,  # None if no contract baseline set
    "delta_pct": float | None,
    "recommendation": str | None,
    "rationale": str,                 # one-line human-readable
    "last_updated": str               # ISO date of most recent price entry
}
```

`rationale` examples:
- `"Market $142/mt below contract escalation — opportunistic buy window"`
- `"Copper 11.2% above escalation rate — escalation clause review warranted"`
- `"No contract baseline set — add one to enable delta analysis"`

---

## Flask Layer (`app.py`)

### Routes

| Method | Path | Action |
|---|---|---|
| GET | `/` | Load all 3 metals, call `generate_brief` for each, render `dashboard.html` |
| GET | `/contracts` | Fetch current effective baseline per metal, render `contracts.html` with that data |
| POST | `/contracts` | Validate + insert baseline, redirect to `/` |
| POST | `/refresh` | Fetch live prices via yfinance + FRED, upsert `prices` table, redirect to `/` |

### Input validation (POST /contracts)
- `metal` must be one of `['steel', 'aluminum', 'copper']`
- `baseline_price` must parse as float > 0
- `baseline_date` must parse as ISO date, not in the future
- On validation failure: re-render form with inline error message (no 400 page)

### `dashboard.html` — three metal cards

Each card displays:
- Metal name + current price (USD/mt)
- MA4 and MA12 with directional indicator vs. current price (↑ above MA / ↓ below MA)
- Escalated contract price + delta percentage (green if negative, red if positive)
- Recommendation badge: BUY (blue) / HOLD (grey) / WATCH (orange) / RENEGOTIATE (red)
- One-line rationale
- "Last updated: YYYY-MM-DD"

Top of page: "Refresh prices" button (POST /refresh) and "Add contract baseline" link (GET /contracts).

If no contract baseline exists for a metal, the delta and recommendation cells show "— No baseline set" with a link to add one.

### `contracts.html`

Form fields:
- Metal: `<select>` with options for steel, aluminum, copper
- Baseline price (USD/mt): `<input type="number" step="0.01">`
- Locked date: `<input type="date">`

Displays current effective baseline per metal in a small table above the form.

---

## Test Plan (`tests/test_engine.py`)

All tests import `engine.py` directly. No Flask context needed.

| # | Test | Covers |
|---|---|---|
| 1 | `test_ma_4week_correct` | Correct 4-week avg from known sequence |
| 2 | `test_ma_12week_correct` | Correct 12-week avg from known sequence |
| 3 | `test_ma_insufficient_data_returns_none` | Fewer than `window` prices → `None` |
| 4 | `test_escalated_price_6month_increase` | PPI rise correctly scales baseline up |
| 5 | `test_escalated_price_same_date` | Returns `baseline_price` when dates equal |
| 6 | `test_escalated_price_decrease` | PPI drop correctly scales baseline down |
| 7 | `test_delta_positive` | Positive delta when spot > escalated |
| 8 | `test_delta_negative` | Negative delta when spot < escalated |
| 9 | `test_recommendation_buy` | `delta = -5.0` → `BUY` |
| 10 | `test_recommendation_hold_at_zero` | `delta = 0.0` → `HOLD` |
| 11 | `test_recommendation_hold_at_boundary` | `delta = 3.0` → `HOLD` (inclusive) |
| 12 | `test_recommendation_watch` | `delta = 5.5` → `WATCH` |
| 13 | `test_recommendation_renegotiate` | `delta = 8.1` → `RENEGOTIATE` |

---

## Interview Defense Coverage

| Question | Where the answer lives |
|---|---|
| What data sources does it pull from? | yfinance HG=F (copper spot), FRED PPI series WPU101/WPU102102/WPU10220 (steel + aluminum prices and all escalation indices), seeded LME historical CSV for depth |
| What does the contract-vs-market comparison show? | `calculate_contract_delta` — how far spot has drifted from what the PPI escalation clause predicts |
| What would you do if copper is 8% above the escalation rate? | Dashboard shows WATCH at 8.0% exactly; RENEGOTIATE triggers above 8% — escalation clause review |
| What's a limitation of using LME spot prices for automotive contracts? | Spot prices don't reflect delivery premiums, freight, or alloy surcharges that actual OEM contracts include — they're a directional signal, not a billing price |

---

## Out of Scope

- Multi-user auth
- Email/iMessage delivery of the brief (unlike the trading brief system — this is UI-first)
- Options or derivatives pricing
- Currency conversion (all prices in USD/mt)
- Docker — install via `pip install -r requirements.txt`

---

## Dependencies (`requirements.txt`)

```
flask>=3.0
pandas>=2.0
yfinance>=0.2
requests>=2.31
python-dotenv>=1.0
pytest>=8.0
```

---

## README Framing

> Automotive Commodity Procurement Tracker — monitors LME steel, aluminum, and copper prices against historical baselines and supplier contract escalation rates, generating weekly buy/hold/watch/renegotiate recommendations for direct material cost reduction analysis. Modeled on the analysis Stellantis purchasing teams perform on direct material sourcing.

---

*Pattern reference: same architecture as the trading brief system (API → pandas → structured brief), applied to a domain-specific procurement problem. See [[trading-brief-system]] and [[AI-Workflow-Reference]].*
