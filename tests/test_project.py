"""Checks for the metric formulas and the API. Run: python -m pytest"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "api")]

import clean_nav  # noqa: E402
from app import app  # noqa: E402
from cleaning_log import log_cleaning  # noqa: E402
from compute_day6_analytics import sector_hhi, sip_continuity, var_cvar  # noqa: E402
from compute_metrics import alpha_beta, drawdown_table, rolling_alpha, trailing_cagr  # noqa: E402
from live_nav_fetch import same_fund  # noqa: E402
from portfolio_optimization import MAX_WEIGHT, optimise  # noqa: E402
from recommender import recommend_funds  # noqa: E402


def test_clean_nav_rejects_bad_values_then_fills_publication_days(tmp_path, monkeypatch, capsys):
    # 24 Jan has a good then a bad NAV, 25 Jan is bad, 26 Jan is a market holiday, 29 Jan is missing
    pd.DataFrame({"amfi_code": 1, "date": ["2024-01-23", "2024-01-24", "2024-01-24", "2024-01-25", "2024-01-30", "2024-01-30"],
                  "nav": [100, 102, 0, -5, 101, 103]}).to_csv(tmp_path / "02_nav_history.csv", index=False)
    pd.DataFrame({"date": ["23-01-2024", "24-01-2024", "25-01-2024", "29-01-2024", "30-01-2024"]}).to_csv(tmp_path / "mfapi_key_schemes.csv", index=False)
    monkeypatch.setattr(clean_nav, "RAW_DIR", tmp_path)
    monkeypatch.setattr(clean_nav, "PROCESSED_DIR", tmp_path)
    monkeypatch.setattr(clean_nav, "OUTPUT_FILE", tmp_path / "clean_nav.csv")
    clean_nav.main()
    clean = pd.read_csv(tmp_path / "clean_nav.csv")
    assert list(clean.date) == ["2024-01-23", "2024-01-24", "2024-01-25", "2024-01-29", "2024-01-30"]
    assert list(clean.nav) == [100, 102, 102, 102, 103]
    log = capsys.readouterr().out
    for line in ("Duplicates removed       : 1", "Missing values filled    : 2", "Invalid records rejected : 2", "PASSED"):
        assert line in log


def test_cleaning_log_fails_when_rows_go_missing():
    raw = pd.DataFrame({"a": [1, 2, 3]})
    assert log_cleaning("ok", raw, raw[:2], duplicates=1, rejected=0, checks={})
    assert not log_cleaning("lost a row", raw, raw[:2], duplicates=0, rejected=0, checks={})


def test_cagr_doubles_in_one_year_and_is_empty_without_history():
    nav = pd.DataFrame({1: np.linspace(100.0, 200.0, 253)}, index=pd.bdate_range("2024-01-01", periods=253))
    assert trailing_cagr(nav, 1)[1] == pytest.approx(100)
    assert np.isnan(trailing_cagr(nav, 5)[1])


def test_alpha_beta_recovers_known_values():
    market = pd.Series(np.random.default_rng(0).normal(0, 0.01, 500))
    fit = alpha_beta(pd.DataFrame({1: 0.0002 + 1.5 * market}), market).loc[1]
    assert fit.beta == pytest.approx(1.5)
    assert fit.alpha_pct == pytest.approx(0.0002 * 252 * 100)


def test_drawdown_finds_peak_and_trough():
    nav = pd.DataFrame({1: [100, 120, 90, 110]}, index=pd.date_range("2024-01-01", periods=4))
    row = drawdown_table(nav).loc[1]
    assert row.max_drawdown_pct == pytest.approx(-25)
    assert (str(row.peak_date), str(row.trough_date)) == ("2024-01-02", "2024-01-03")


def test_cvar_is_never_better_than_var():
    risk = var_cvar(pd.DataFrame({1: np.random.default_rng(1).normal(0, 0.01, 1000)}))
    assert risk.cvar_95_daily[1] <= risk.var_95_daily[1] < 0


def test_sip_gap_rule_and_hhi():
    dates = pd.date_range("2024-01-01", periods=6, freq="30D").append(pd.date_range("2024-01-01", periods=6, freq="40D"))
    sips = pd.DataFrame({"investor_id": ["A"] * 6 + ["B"] * 6, "transaction_date": dates})
    assert sip_continuity(sips).set_index("investor_id").status.to_dict() == {"A": "on-track", "B": "at-risk"}
    holdings = pd.DataFrame({"amfi_code": 1, "sector": ["IT", "IT", "Banking"], "weight_pct": [25, 25, 50]})
    assert sector_hhi(holdings)[1] == pytest.approx(0.5)


def test_recommender_never_exceeds_the_risk_appetite():
    assert set(recommend_funds("Low", 10).risk_category) == {"Low"}
    assert set(recommend_funds("Moderate", 10).risk_category) == {"Moderate"}


def test_scheme_names_are_matched_across_renames():
    assert same_fund("SBI Bluechip Fund - Regular Plan - Growth", "SBI Large Cap Fund - Regular Plan - Growth")
    assert not same_fund("HDFC Top 100 Fund - Direct Plan - Growth", "SBI SMALL CAP FUND - Direct Plan - Growth")


def test_rolling_alpha_matches_a_regression_on_the_last_window():
    rng = np.random.default_rng(1)
    market, fund = pd.Series(rng.normal(0, 0.01, 200)), pd.DataFrame({1: rng.normal(0.001, 0.01, 200)})
    rolled = rolling_alpha(fund, market, 63)
    assert len(rolled) == 200 - 63 + 1
    assert rolled[1].iloc[-1] == pytest.approx(alpha_beta(fund.tail(63), market.tail(63)).alpha_pct[1])


def test_portfolio_weights_are_valid():
    w = optimise(np.array([0.1, 0.12, 0.2]), np.diag([0.01, 0.02, 0.09]), sharpe=True)
    assert w.sum() == pytest.approx(1) and (w >= -1e-9).all() and (w <= MAX_WEIGHT + 1e-9).all()


@pytest.mark.parametrize("url, status", [
    ("/", 200), ("/api/funds", 200), ("/api/funds/148567", 200), ("/api/funds/1", 404), ("/api/sip-trend", 200),
    ("/api/recommend?risk=High", 200), ("/api/recommend?risk=Extreme", 400), ("/api/recommend?top=99", 400),
    ("/api/funds/148567/nav?start=2026-05-01", 200), ("/api/funds/148567/nav?start=yesterday", 400)])
def test_api_status(url, status):
    assert app.test_client().get(url).status_code == status


def test_api_filters_and_ignores_sql_in_values():
    client = app.test_client()
    assert {f["category"] for f in client.get("/api/funds?category=Debt").json} == {"Debt"}
    assert client.get("/api/funds?category=Debt' OR '1'='1").json == []
