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


if __name__ == "__main__":
    app.run(debug=True)
