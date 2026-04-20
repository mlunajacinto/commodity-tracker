import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", "commodity_tracker.db")


def init_db(db_path: str = DB_PATH) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS prices (
                id               INTEGER PRIMARY KEY,
                metal            TEXT    NOT NULL,
                date             TEXT    NOT NULL,
                price_usd_per_mt REAL    NOT NULL,
                source           TEXT    NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_prices_metal_date
                ON prices (metal, date);

            CREATE TABLE IF NOT EXISTS contracts (
                id             INTEGER PRIMARY KEY,
                metal          TEXT    NOT NULL,
                baseline_price REAL    NOT NULL,
                baseline_date  TEXT    NOT NULL,
                created_at     TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ppi_cache (
                id     INTEGER PRIMARY KEY,
                metal  TEXT    NOT NULL,
                date   TEXT    NOT NULL,
                value  REAL    NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_ppi_metal_date
                ON ppi_cache (metal, date);
        """)
    _seed_if_empty(db_path)


def _seed_if_empty(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
    if count == 0:
        try:
            from seed import run as seed_run
            seed_run(db_path)
        except ImportError:
            pass  # seed.py not yet created


def insert_price(
    metal: str, date: str, price: float, source: str, db_path: str = DB_PATH
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO prices (metal, date, price_usd_per_mt, source) "
            "VALUES (?, ?, ?, ?)",
            (metal, date, price, source),
        )


def get_prices(
    metal: str, n_weeks: int, db_path: str = DB_PATH
) -> list[tuple[str, float]]:
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT date, price_usd_per_mt FROM prices "
            "WHERE metal = ? ORDER BY date DESC LIMIT ?",
            (metal, n_weeks),
        ).fetchall()
    return list(reversed(rows))  # oldest-first for engine functions


def insert_contract(
    metal: str, baseline_price: float, baseline_date: str, db_path: str = DB_PATH
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO contracts (metal, baseline_price, baseline_date, created_at) "
            "VALUES (?, ?, ?, ?)",
            (metal, baseline_price, baseline_date, datetime.now(timezone.utc).isoformat()),
        )


def get_latest_contract(metal: str, db_path: str = DB_PATH) -> dict | None:
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT baseline_price, baseline_date FROM contracts "
            "WHERE metal = ? ORDER BY id DESC LIMIT 1",
            (metal,),
        ).fetchone()
    if row is None:
        return None
    return {"baseline_price": row[0], "baseline_date": row[1]}


def insert_ppi(
    metal: str, date: str, value: float, db_path: str = DB_PATH
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ppi_cache (metal, date, value) VALUES (?, ?, ?)",
            (metal, date, value),
        )


def get_ppi_series(metal: str, db_path: str = DB_PATH) -> list[tuple[str, float]]:
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT date, value FROM ppi_cache WHERE metal = ? ORDER BY date ASC",
            (metal,),
        ).fetchall()
    return [(row[0], row[1]) for row in rows]
