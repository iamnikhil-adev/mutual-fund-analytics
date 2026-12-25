"""Create the Day 6 deliverables: VaR/CVaR, rolling Sharpe, cohorts, SIP continuity and sector HHI."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA_DIR = Path("data/processed")
CHART_DIR = Path("reports/charts")
VIOLET, ORANGE = "#5B3FD6", "#F97316"


def var_cvar(returns: pd.DataFrame, level: float = 0.05) -> pd.DataFrame:
    """Historical VaR is the 5th percentile of daily returns; CVaR is the mean at or below it."""
    var = returns.quantile(level)
    return pd.DataFrame({"n_obs": returns.count(), "var_95_daily": var, "cvar_95_daily": returns[returns <= var].mean()})


def sip_continuity(sips: pd.DataFrame, min_count: int = 6, max_gap: int = 35) -> pd.DataFrame:
    """Average days between SIPs for investors with enough history; long gaps are at-risk."""
    dates = sips.sort_values("transaction_date").groupby("investor_id").transaction_date.agg(["count", "min", "max"])
    dates = dates[dates["count"] >= min_count]
    gap = (dates["max"] - dates["min"]).dt.days / (dates["count"] - 1)
    return pd.DataFrame({"tx_count": dates["count"], "avg_gap_days": gap.round(1), "status": np.where(gap > max_gap, "at-risk", "on-track")}).reset_index()


def cohort_table(tx: pd.DataFrame, names: pd.Series) -> pd.DataFrame:
    """SIP size, money invested and favourite scheme by the year of each investor's first transaction."""
    first = tx.groupby("investor_id").transaction_date.min().dt.year.rename("cohort_year")
    sips = tx[tx.transaction_type == "SIP"].merge(first, on="investor_id")
    invested = tx[tx.transaction_type != "Redemption"].merge(first, on="investor_id").groupby("cohort_year").amount_inr.sum()
    out = sips.groupby("cohort_year").agg(sip_investors=("investor_id", "nunique"), avg_sip_amount=("amount_inr", "mean"),
                                          sip_total=("amount_inr", "sum"), top_amfi_code=("amfi_code", lambda s: s.value_counts().idxmax()))
    out.insert(3, "total_invested", invested)  # SIP plus lumpsum
    return out.assign(top_scheme=out.top_amfi_code.map(names)).reset_index()


def sector_hhi(holdings: pd.DataFrame) -> pd.Series:
    """Sum of squared sector weights: 1 means one sector, lower means more diversified."""
    weights = holdings.groupby(["amfi_code", "sector"]).weight_pct.sum() / 100
    return (weights ** 2).groupby("amfi_code").sum().rename("sector_hhi").sort_values(ascending=False)


def main() -> None:
    fund = pd.read_csv(DATA_DIR / "clean_fund_master.csv").set_index("amfi_code")
    names = fund.scheme_name.str.replace(r" - Regular( Plan)?( - Growth)?$", "", regex=True).str.replace(r" - Direct( Plan)?( - Growth)?$", " (Direct)", regex=True)
    nav = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
    tx = pd.read_csv(DATA_DIR / "clean_transactions.csv", parse_dates=["transaction_date"])
    returns = nav.pct_change().dropna()

    risk = var_cvar(returns).join(fund)
    risk.to_csv(DATA_DIR / "var_cvar_report.csv", index_label="amfi_code")

    # Rolling 90-day Sharpe as defined in the brief: mean / std x sqrt(252)
    top = pd.read_csv(DATA_DIR / "fund_scorecard.csv").amfi_code.head(5)
    rolling = returns[top].rolling(90).mean() / returns[top].rolling(90).std() * np.sqrt(252)
    fig, ax = plt.subplots(figsize=(12, 5.2))
    for code, colour in zip(top, [VIOLET, ORANGE, "#0F9D8A", "#C026D3", "#8A6D3B"]):
        ax.plot(rolling[code], lw=1.4, color=colour, label=names[code])
    ax.axhline(0, color="#1F1147", lw=1, ls="--")
    ax.set_title("Rolling 90-day Sharpe ratio, five highest-scoring funds", fontweight="bold")
    ax.set_ylabel("Annualised ratio")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9, ncols=2)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "rolling_sharpe_chart.png", dpi=200)
    plt.close(fig)

    cohort_table(tx, names).to_csv(DATA_DIR / "cohort_analysis.csv", index=False)
    continuity = sip_continuity(tx[tx.transaction_type == "SIP"])
    continuity.to_csv(DATA_DIR / "sip_continuity.csv", index=False)

    hhi = sector_hhi(pd.read_csv(DATA_DIR / "clean_portfolio_holdings.csv"))
    hhi.to_frame().join(fund).to_csv(DATA_DIR / "sector_hhi.csv", index_label="amfi_code")
    shown = hhi.head(15)[::-1]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh([names[c] for c in shown.index], shown, color=VIOLET)
    ax.set_title("Fifteen most concentrated equity schemes", fontweight="bold")
    ax.set_xlabel("Sector HHI (higher = fewer sectors)")
    ax.bar_label(ax.containers[0], fmt="%.3f", padding=3, fontsize=8)
    ax.margins(x=0.1)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "sector_hhi.png", dpi=200)
    plt.close(fig)

    print(f"Highest one-day 95% VaR : {names[risk.var_95_daily.idxmin()]} ({risk.var_95_daily.min():.2%})")
    print(f"Most concentrated scheme: {names[hhi.index[0]]} (HHI {hhi.iloc[0]:.3f})")
    print(f"SIP investors on track  : {(continuity.status == 'on-track').mean():.1%} of {len(continuity):,}")


if __name__ == "__main__":
    main()
