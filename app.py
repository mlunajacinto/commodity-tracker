import os

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, url_for

load_dotenv()

import db
import engine

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-in-prod")

METALS = ["steel", "aluminum", "copper"]

with app.app_context():
    db.init_db()


@app.route("/")
def dashboard():
    briefs = []
    for metal in METALS:
        prices = db.get_prices(metal, 12)
        contract = db.get_latest_contract(metal)
        ppi_series = db.get_ppi_series(metal)
        brief = engine.generate_brief(metal, prices, contract, ppi_series)
        briefs.append(brief)
    return render_template("dashboard.html", briefs=briefs)


@app.route("/contracts", methods=["GET"])
def contracts_page():
    current = {m: db.get_latest_contract(m) for m in METALS}
    return render_template("contracts.html", current=current, metals=METALS)


@app.route("/contracts", methods=["POST"])
def add_contract():
    from datetime import date as date_type

    metal = request.form.get("metal", "").strip()
    price_raw = request.form.get("baseline_price", "").strip()
    date_raw = request.form.get("baseline_date", "").strip()

    errors = []
    price = None
    parsed_date = None

    if metal not in METALS:
        errors.append("Metal must be steel, aluminum, or copper.")
    try:
        price = float(price_raw)
        if price <= 0:
            raise ValueError
    except (ValueError, TypeError):
        errors.append("Baseline price must be a positive number.")
        price = None
    try:
        parsed_date = date_type.fromisoformat(date_raw)
        if parsed_date > date_type.today():
            errors.append("Baseline date cannot be in the future.")
    except (ValueError, TypeError):
        errors.append("Baseline date must be a valid date (YYYY-MM-DD).")

    if errors:
        current = {m: db.get_latest_contract(m) for m in METALS}
        return render_template(
            "contracts.html",
            current=current,
            metals=METALS,
            errors=errors,
            form_values={"metal": metal, "baseline_price": price_raw, "baseline_date": date_raw},
        )

    db.insert_contract(metal, price, date_raw)
    return redirect(url_for("dashboard"))


@app.route("/refresh", methods=["POST"])
def refresh_prices():
    from datetime import date
    today = date.today().isoformat()
    from fetchers import fetch_copper_spot, fetch_ppi_series
    copper_spot = fetch_copper_spot()
    if copper_spot:
        db.insert_price("copper", today, copper_spot, "live")
    for metal in METALS:
        series = fetch_ppi_series(metal)
        for date_str, value in series:
            db.insert_ppi(metal, date_str, value)
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
