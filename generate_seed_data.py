"""Run once: python generate_seed_data.py — creates data/ CSV and JSON seed files."""
import csv
import json
import math
import random
from datetime import date, timedelta

random.seed(42)


def weekly_dates(start: date, n: int):
    d = start
    for _ in range(n):
        yield d.isoformat()
        d += timedelta(weeks=1)


def monthly_dates(start: date, n: int):
    d = date(start.year, start.month, 1)
    for _ in range(n):
        yield d.isoformat()
        d = date(d.year + (d.month // 12), (d.month % 12) + 1, 1)


def gen_series(start_val: float, n: int, volatility: float, trend: float):
    vals = []
    v = start_val
    for i in range(n):
        noise = random.gauss(0, volatility)
        seasonal = math.sin(i / 8) * volatility * 0.3
        v = v * (1 + trend) + noise + seasonal
        vals.append(round(v, 2))
    return vals


start = date(2024, 4, 1)
n_weeks = 104

price_params = {
    "steel":    {"start": 600.0,  "vol": 8.0,  "trend": 0.001},
    "aluminum": {"start": 2450.0, "vol": 30.0, "trend": 0.0005},
    "copper":   {"start": 9200.0, "vol": 120.0, "trend": 0.001},
}
ppi_params = {
    "steel":    {"start": 128.5, "vol": 0.8,  "trend": 0.001},
    "aluminum": {"start": 108.2, "vol": 0.5,  "trend": 0.0008},
    "copper":   {"start": 340.0, "vol": 4.0,  "trend": 0.002},
}

dates_weekly = list(weekly_dates(start, n_weeks))
dates_monthly = list(monthly_dates(start, 25))

with open("data/lme_weekly_prices.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["metal", "date", "price_usd_per_mt"])
    for metal, p in price_params.items():
        for d, price in zip(dates_weekly, gen_series(p["start"], n_weeks, p["vol"], p["trend"])):
            w.writerow([metal, d, price])

with open("data/ppi_monthly.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["metal", "date", "value"])
    for metal, p in ppi_params.items():
        for d, val in zip(dates_monthly, gen_series(p["start"], 25, p["vol"], p["trend"])):
            w.writerow([metal, d, val])

contracts = [
    {"metal": "steel",    "baseline_price": 580.0,  "baseline_date": "2025-04-01"},
    {"metal": "aluminum", "baseline_price": 2450.0, "baseline_date": "2025-10-01"},
    {"metal": "copper",   "baseline_price": 9200.0, "baseline_date": "2025-07-01"},
]
with open("data/seed_contracts.json", "w") as f:
    json.dump(contracts, f, indent=2)

print("Seed data written to data/")
