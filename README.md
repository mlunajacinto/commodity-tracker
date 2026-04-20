# Automotive Commodity Procurement Tracker

Tracks LME steel, aluminum, and copper prices against supplier contract escalation rates and flags weekly BUY / HOLD / WATCH / RENEGOTIATE signals for direct material cost reduction. Built around the escalation-rate analysis Stellantis purchasing teams run on direct material sourcing.

## What It Does

A three-metal dashboard comparing current spot prices to what a PPI-indexed contract escalation clause predicts. A procurement analyst can see at a glance whether to accelerate volume commitments, hold, or trigger a renegotiation.

- **BUY** — market below escalation rate; opportunistic volume increase
- **HOLD** — market in line with contract escalation
- **WATCH** — market elevated; monitor trajectory
- **RENEGOTIATE** — market above contract; escalation clause review warranted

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

23 tests covering engine logic, Flask routes, and edge cases.

## Background

The escalation formula (`escalated = baseline × PPI_current / PPI_at_baseline`) is the standard automotive contract mechanism. The delta shows how far spot prices have moved from what the contract clause predicts, which is the core signal in direct material cost reduction analysis.

Note: LME spot prices don't reflect delivery premiums, freight, or alloy surcharges in OEM contracts. They're directional, not a billing price.
