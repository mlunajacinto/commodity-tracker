import csv
import json
import pathlib
import sqlite3
from datetime import datetime, timezone

_DATA_DIR = pathlib.Path(__file__).parent / "data"


def run(db_path: str) -> None:
    _load_prices(db_path)
    _load_ppi(db_path)
    _load_contracts(db_path)


def _load_prices(db_path: str) -> None:
    with open(_DATA_DIR / "lme_weekly_prices.csv") as f, sqlite3.connect(db_path) as conn:
        reader = csv.DictReader(f)
        conn.executemany(
            "INSERT OR IGNORE INTO prices (metal, date, price_usd_per_mt, source) "
            "VALUES (:metal, :date, :price_usd_per_mt, 'seed')",
            reader,
        )


def _load_ppi(db_path: str) -> None:
    with open(_DATA_DIR / "ppi_monthly.csv") as f, sqlite3.connect(db_path) as conn:
        reader = csv.DictReader(f)
        conn.executemany(
            "INSERT OR IGNORE INTO ppi_cache (metal, date, value) "
            "VALUES (:metal, :date, :value)",
            reader,
        )


def _load_contracts(db_path: str) -> None:
    with open(_DATA_DIR / "seed_contracts.json") as f:
        contracts = json.load(f)
    with sqlite3.connect(db_path) as conn:
        existing = conn.execute("SELECT COUNT(*) FROM contracts").fetchone()[0]
        if existing == 0:
            for c in contracts:
                conn.execute(
                    "INSERT INTO contracts (metal, baseline_price, baseline_date, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (c["metal"], c["baseline_price"], c["baseline_date"],
                     datetime.now(timezone.utc).isoformat()),
                )
