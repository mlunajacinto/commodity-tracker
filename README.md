# Automotive Commodity Procurement Tracker

Monitors LME steel, aluminum, and copper prices against supplier contract escalation rates, generating weekly buy/hold/watch/renegotiate recommendations for direct material cost reduction analysis. Modeled on the analysis Stellantis purchasing teams perform on direct material sourcing.

## What It Does

Three-metal dashboard showing whether current spot prices are running above or below what a PPI-indexed contract escalation clause would predict — so a procurement analyst can quickly see whether to accelerate volume commitments, hold, or trigger a renegotiation clause.

- **BUY** — market materially below escalation rate; opportunistic volume increase
- **HOLD** — market in line with contract escalation
- **WATCH** — market elevated; monitor trajectory
- **RENEGOTIATE** — market significantly above contract; escalation clause review warranted

## Data Sources

- **Steel:** FRED WPU101 (PPI for Iron and Steel) — price proxy and escalation index
- **Aluminum:** FRED WPU102102 (PPI for Primary Aluminum) — price proxy and escalation index
- **Copper:** yfinance HG=F (CME futures, USD/mt) — live spot; FRED WPU10220 — escalation index
- **Historical depth:** 104-week seeded dataset (2024–2026) for moving average computation

## Setup

```bash
git clone <repo>
cd commodity-tracker
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add your free FRED API key
python -m flask run
```

Get a free FRED API key at https://fred.stlouisfed.org/docs/api/api_key.html — no credit card required.

## Architecture

| File | Role |
|------|------|
| `engine.py` | Pure business logic — moving averages, escalation math, recommendations. No Flask dependency. |
| `db.py` | SQLite layer — schema init, seed triggers, read/write helpers |
| `app.py` | Flask routes only — dashboard, contract baseline form, live refresh |
| `fetchers.py` | HTTP wrappers — yfinance + FRED REST API |
| `seed.py` | One-time seeder — CSV → prices, JSON → contracts |

## Tests

```bash
python -m pytest tests/ -v
```

23 tests covering all engine logic, Flask routes, and edge cases.

## Interview Context

The escalation formula (`escalated = baseline × PPI_current / PPI_at_baseline`) is the standard automotive contract mechanism. The delta analysis shows how far spot prices have drifted from what the contract clause predicts — which is the core signal for a direct material cost reduction review.

Limitation: LME spot prices don't reflect delivery premiums, freight, or alloy surcharges in actual OEM contracts — they're a directional signal, not a billing price.
