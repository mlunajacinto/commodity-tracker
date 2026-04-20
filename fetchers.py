import os

import requests
import yfinance as yf

FRED_API_KEY = os.getenv("FRED_API_KEY", "")

FRED_SERIES = {
    "steel":    "WPU101",
    "aluminum": "WPU102102",
    "copper":   "WPU10220",
}

LBS_PER_MT = 2204.623  # HG=F is quoted in USD/lb


def fetch_ppi_series(
    metal: str, start_date: str = "2024-01-01"
) -> list[tuple[str, float]]:
    """
    Returns monthly PPI observations from FRED oldest-first.
    Returns [] on any failure — caller falls back to cached db data.
    """
    series_id = FRED_SERIES.get(metal)
    if not series_id or not FRED_API_KEY:
        return []
    url = "https://api.stlouisfed.org/fred/series/observations"
    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "observation_start": start_date,
        "frequency": "m",
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return [
            (obs["date"], float(obs["value"]))
            for obs in resp.json()["observations"]
            if obs["value"] != "."
        ]
    except Exception:
        return []


def fetch_copper_spot() -> float | None:
    """
    Returns latest CME copper spot in USD/mt via yfinance HG=F.
    HG=F is quoted in USD/lb — multiplied by 2204.623 to convert.
    Returns None on any failure.
    """
    try:
        hist = yf.Ticker("HG=F").history(period="5d")
        if hist.empty:
            return None
        price_per_lb = float(hist["Close"].iloc[-1])
        return round(price_per_lb * LBS_PER_MT, 2)
    except Exception:
        return None
