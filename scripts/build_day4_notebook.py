"""Build notebooks/04_performance_analytics.ipynb for Day 4 metrics and scorecard exports."""

import json
from pathlib import Path

nb_path = Path("notebooks/04_performance_analytics.ipynb")
nb_path.parent.mkdir(parents=True, exist_ok=True)


def md_cell(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip().split("\n")],
    }


def code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.strip().split("\n")],
    }


cells = [
    md_cell(
        """# Bluestock Mutual Fund Analytics — Day 4: Financial Performance & Risk Metrics
This notebook audits the Day 4 financial metrics, exports the rubric-aligned CSV tables (`cagr_report.csv`, `sharpe_values.csv`, `sortino_values.csv`, `alpha_beta.csv`, `max_drawdown.csv`, `fund_scorecard.csv`), and summarizes the risk-adjusted leaderboard.

### Formula Audit
- **Annualization:** Trading-day convention (`TRADING_DAYS = 252`, `252 / n_trading_days` for CAGR, `sqrt(252)` for volatility & downside deviation).
- **Risk-Free Rate ($R_f$):** `6.5%` p.a. (India 91-day T-bill proxy) applied to Sharpe and Sortino ratios.
- **OLS Alpha & Beta:** Computed against `NIFTY50` for both the Full Window (2022–2026) and Clean Window (pre-May 2024).
- **Max Drawdown:** Negative peak-to-trough percentage drop; `fund_scorecard.csv` combines normalized CAGR, Sharpe, Sortino, and (1 + Max Drawdown) into a composite score."""
    ),
    code_cell(
        """from pathlib import Path
import pandas as pd
import numpy as np

DATA_DIR = Path("../data/processed") if Path("../data/processed").exists() else Path("data/processed")
metrics_df = pd.read_csv(DATA_DIR / "scheme_metrics_day4.csv")
print(f"Loaded {len(metrics_df)} schemes from {DATA_DIR / 'scheme_metrics_day4.csv'}")
metrics_df.head(3)"""
    ),
    code_cell(
        """# Export rubric-aligned CSVs
cagr_report = metrics_df[["amfi_code", "scheme_name", "fund_house", "category", "n_trading_days", "cagr_pct"]].sort_values("cagr_pct", ascending=False)
sharpe_values = metrics_df[["amfi_code", "scheme_name", "category", "cagr_pct", "volatility_ann_pct", "sharpe_ratio"]].sort_values("sharpe_ratio", ascending=False)
sortino_values = metrics_df[["amfi_code", "scheme_name", "category", "cagr_pct", "downside_dev_pct", "sortino_ratio"]].sort_values("sortino_ratio", ascending=False)
alpha_beta = metrics_df[["amfi_code", "scheme_name", "category", "beta_full", "alpha_full_pct", "beta_pre_may24", "alpha_pre_may24_pct", "tracking_error_pct", "info_ratio_pre_may24"]].sort_values("alpha_pre_may24_pct", ascending=False)
max_drawdown = metrics_df[["amfi_code", "scheme_name", "category", "max_drawdown_pct", "calmar_ratio"]].sort_values("max_drawdown_pct", ascending=True)

# Composite Fund Scorecard (weighted z-score / min-max normalized)
sc = metrics_df.copy()
for col in ["cagr_pct", "sharpe_ratio", "sortino_ratio"]:
    sc[f"{col}_norm"] = (sc[col] - sc[col].min()) / (sc[col].max() - sc[col].min())
# Less negative drawdown is better
sc["mdd_norm"] = (sc["max_drawdown_pct"] - sc["max_drawdown_pct"].min()) / (sc["max_drawdown_pct"].max() - sc["max_drawdown_pct"].min())
sc["composite_score"] = (
    0.30 * sc["cagr_pct_norm"]
    + 0.30 * sc["sharpe_ratio_norm"]
    + 0.25 * sc["sortino_ratio_norm"]
    + 0.15 * sc["mdd_norm"]
).round(4)

fund_scorecard = sc[["amfi_code", "scheme_name", "fund_house", "category", "cagr_pct", "sharpe_ratio", "sortino_ratio", "max_drawdown_pct", "composite_score"]].sort_values("composite_score", ascending=False)

exports = {
    "cagr_report.csv": cagr_report,
    "sharpe_values.csv": sharpe_values,
    "sortino_values.csv": sortino_values,
    "alpha_beta.csv": alpha_beta,
    "max_drawdown.csv": max_drawdown,
    "fund_scorecard.csv": fund_scorecard,
}
for fname, df_out in exports.items():
    df_out.to_csv(DATA_DIR / fname, index=False)
    print(f"Exported {fname}: {len(df_out)} rows")"""
    ),
    code_cell(
        """# Top 10 Composite Fund Scorecard
fund_scorecard.head(10)"""
    ),
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print(f"Wrote {nb_path}")
