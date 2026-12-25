"""Read-only JSON API over the project database.

Run: python api/app.py   then open http://127.0.0.1:5000/
"""

import sqlite3
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from recommender import RISK_MAP, recommend_funds  # noqa: E402

app = Flask(__name__)
app.json.sort_keys = False


def query(sql: str, params: tuple = ()) -> list[dict]:
    """Run a read-only query. Values always go through parameters, never into the SQL text."""
    with sqlite3.connect(f"file:{(ROOT / 'bluestock_mf.db').as_posix()}?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute(sql, params)]


def bad_request(message: str):
    return jsonify(error=message), 400


@app.get("/")
def index():
    return jsonify(service="Bluestock Mutual Fund Analytics API", endpoints=[
        "/api/funds?category=Equity&fund_house=SBI Mutual Fund", "/api/funds/<amfi_code>",
        "/api/funds/<amfi_code>/nav?start=2026-01-01&end=2026-03-31", "/api/recommend?risk=Moderate&top=3", "/api/sip-trend"])


@app.get("/api/funds")
def funds():
    """All schemes, optionally filtered by category or fund house."""
    return jsonify(query("""SELECT amfi_code, scheme_name, fund_house, category, sub_category, plan, risk_category, expense_ratio_pct
                            FROM dim_fund WHERE (?1 IS NULL OR category = ?1) AND (?2 IS NULL OR fund_house = ?2) ORDER BY scheme_name""",
                         (request.args.get("category"), request.args.get("fund_house"))))


@app.get("/api/funds/<int:code>")
def fund(code: int):
    """One scheme with its risk and return metrics and its scorecard rank."""
    rows = query("SELECT * FROM dim_fund WHERE amfi_code = ?", (str(code),))
    if not rows:
        return jsonify(error=f"No scheme with code {code}"), 404
    score = pd.read_csv(ROOT / "data/processed/fund_scorecard.csv").set_index("amfi_code").loc[code]
    fields = ["cagr_3yr_pct", "sharpe_ratio", "max_drawdown_pct", "composite_score", "rank"]
    return jsonify({**rows[0], **{f: score[f].item() for f in fields}})


@app.get("/api/funds/<int:code>/nav")
def nav(code: int):
    """Daily NAV between two dates (YYYY-MM-DD)."""
    try:
        start = date.fromisoformat(request.args.get("start", "2022-01-01")).isoformat()
        end = date.fromisoformat(request.args.get("end", "2100-01-01")).isoformat()
    except ValueError:
        return bad_request("start and end must be dates in YYYY-MM-DD form")
    rows = query("SELECT date, nav FROM fact_nav WHERE amfi_code = ? AND date BETWEEN ? AND ? ORDER BY date", (str(code), start, end))
    return jsonify(amfi_code=code, count=len(rows), nav=rows)


@app.get("/api/recommend")
def recommend():
    """Highest Sharpe ratios within the risk grades that match an appetite."""
    risk, top = request.args.get("risk", "Moderate"), request.args.get("top", "3")
    if risk.lower() not in RISK_MAP:
        return bad_request("risk must be Low, Moderate or High")
    if not top.isdigit() or not 1 <= int(top) <= 10:
        return bad_request("top must be a whole number from 1 to 10")
    return jsonify(risk=risk.title(), funds=recommend_funds(risk, int(top)).to_dict("records"),
                   note="Based on simulated NAV data. Not investment advice.")


@app.get("/api/sip-trend")
def sip_trend():
    """Monthly industry SIP inflow with growth on the same month last year."""
    return jsonify(query("SELECT month, sip_inflow_crore, active_sip_accounts_crore, yoy_growth_pct FROM fact_sip_industry ORDER BY month"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
