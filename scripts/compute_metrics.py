"""Create the Day 4 deliverables with the formulas given in the project brief.

Outputs in data/processed: returns_computed, cagr_report, sharpe_values, sortino_values,
alpha_beta, max_drawdown, fund_scorecard and rolling_alpha. Also saves benchmark_chart.png and
rolling_alpha_chart.png in reports/charts.
Run compute_day4_metrics.py first: it supplies the full-window Sharpe and Sortino ratios.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import linregress

DATA_DIR = Path("data/processed")
CHART_DIR = Path("reports/charts")
TRADING_DAYS = 252
QUARTER = 63  # trading days in three months
COLOURS = ["#5B3FD6", "#F97316", "#0F9D8A", "#C026D3", "#8A6D3B"]
# Scorecard weights from the brief. Every measure is ranked 0-100 before weighting.
WEIGHTS = {"cagr_3yr_pct": 0.30, "sharpe_ratio": 0.25, "alpha_pct": 0.20, "expense_ratio_pct": 0.15, "max_drawdown_pct": 0.10}


def trailing_cagr(nav: pd.DataFrame, years: int) -> pd.Series:
    """Annualised growth over the last `years` of 252 trading days; empty when the history is too short."""
    days = years * TRADING_DAYS
    if len(nav) <= days:
        return pd.Series(np.nan, index=nav.columns)
    return ((nav.iloc[-1] / nav.iloc[-1 - days]) ** (1 / years) - 1) * 100


def alpha_beta(returns: pd.DataFrame, benchmark: pd.Series) -> pd.DataFrame:
    """OLS of daily fund returns on the benchmark. Alpha = intercept x 252."""
    rows = {}
    for code in returns:
        fit = linregress(benchmark, returns[code])
        active = returns[code] - benchmark
        rows[code] = {"beta": fit.slope, "alpha_pct": fit.intercept * TRADING_DAYS * 100, "r_squared": fit.rvalue ** 2,
                      "p_value_beta": fit.pvalue, "tracking_error_pct": active.std() * np.sqrt(TRADING_DAYS) * 100}
    return pd.DataFrame(rows).T


def rolling_alpha(returns: pd.DataFrame, benchmark: pd.Series, window: int = QUARTER) -> pd.DataFrame:
    """Annualised alpha (%) from the same OLS as alpha_beta, refitted on each trailing window."""
    market = benchmark.rolling(window)
    beta = returns.apply(lambda r: r.rolling(window).cov(benchmark)).div(market.var(), axis=0)
    return ((returns.rolling(window).mean() - beta.mul(market.mean(), axis=0)) * TRADING_DAYS * 100).dropna()


def drawdown_table(nav: pd.DataFrame) -> pd.DataFrame:
    """Deepest fall from a previous peak, with the dates it started and bottomed."""
    dd = nav / nav.cummax() - 1
    trough = dd.idxmin()
    peak = pd.Series({c: nav.loc[: trough[c], c].idxmax() for c in nav})
    return pd.DataFrame({"max_drawdown_pct": dd.min() * 100, "peak_date": peak.dt.date, "trough_date": trough.dt.date})


def scorecard(table: pd.DataFrame) -> pd.Series:
    """Composite 0-100 score. Lower expense ratio is better; less negative drawdown is better."""
    ranks = {c: table[c].rank(pct=True, ascending=c != "expense_ratio_pct") * 100 for c in WEIGHTS}
    return sum(WEIGHTS[c] * ranks[c] for c in WEIGHTS)


def benchmark_chart(nav: pd.DataFrame, bench: pd.DataFrame, codes: list, names: pd.Series, errors: pd.Series) -> None:
    start = nav.index[-1] - pd.DateOffset(years=3)
    fig, ax = plt.subplots(figsize=(12, 6))
    for code, colour in zip(codes, COLOURS):
        line = nav.loc[start:, code]
        ax.plot(line / line.iloc[0] * 100, color=colour, lw=1.6, label=f"{names[code]} (tracking error {errors[code]:.0f}%)")
    for index, style in (("NIFTY50", "-"), ("NIFTY100", "--")):
        line = bench.loc[start:, index]
        ax.plot(line / line.iloc[0] * 100, color="#1F1147", ls=style, lw=2, label=index)
    ax.set_title("Top five funds against Nifty 50 and Nifty 100, last three years (start = 100)", fontweight="bold")
    ax.set_ylabel("Indexed value")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "benchmark_chart.png", dpi=200)
    plt.close(fig)


def rolling_alpha_chart(alpha: pd.DataFrame, names: pd.Series) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    for code, colour in zip(alpha, COLOURS):
        ax.plot(alpha[code], color=colour, lw=1.4, label=names[code])
    ax.axhline(0, color="#1F1147", lw=1, ls="--")
    ax.set_title("Rolling 3-month alpha against Nifty 100, five highest-scoring funds", fontweight="bold")
    ax.set_ylabel("Annualised alpha (%)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9, ncols=5, loc="upper center", bbox_to_anchor=(0.5, -0.07), frameon=False)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "rolling_alpha_chart.png", dpi=200)
    plt.close(fig)


def main() -> None:
    fund = pd.read_csv(DATA_DIR / "clean_fund_master.csv").set_index("amfi_code")
    full = pd.read_csv(DATA_DIR / "scheme_metrics_day4.csv").set_index("amfi_code")
    nav = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
    bench = pd.read_csv(DATA_DIR / "clean_benchmark_indices.csv", parse_dates=["date"]).pivot(index="date", columns="index_name", values="close_value")

    returns = nav.pct_change().dropna()
    long = returns.reset_index().melt(id_vars="date", var_name="amfi_code", value_name="daily_return")
    long["daily_return"] = long["daily_return"].round(8)
    long[["amfi_code", "date", "daily_return"]].to_csv(DATA_DIR / "returns_computed.csv", index=False)

    ids = fund[["scheme_name", "fund_house", "category"]]
    cagr = ids.assign(annualised_return_pct=((1 + returns).prod() ** (TRADING_DAYS / len(returns)) - 1) * 100,
                      cagr_1yr_pct=trailing_cagr(nav, 1), cagr_3yr_pct=trailing_cagr(nav, 3), cagr_5yr_pct=trailing_cagr(nav, 5),
                      cagr_full_pct=full.cagr_pct)
    n100, n50 = (bench[i].pct_change().reindex(returns.index) for i in ("NIFTY100", "NIFTY50"))
    ab = alpha_beta(returns, n100)
    ab["tracking_error_nifty50_pct"] = alpha_beta(returns, n50).tracking_error_pct
    drawdown = drawdown_table(nav)

    score = ids.assign(cagr_3yr_pct=cagr.cagr_3yr_pct, sharpe_ratio=full.sharpe_ratio, alpha_pct=ab.alpha_pct,
                       expense_ratio_pct=fund.expense_ratio_pct, max_drawdown_pct=drawdown.max_drawdown_pct)
    score["composite_score"] = scorecard(score)
    score = score.sort_values("composite_score", ascending=False)
    score["rank"] = range(1, len(score) + 1)

    outputs = {
        "cagr_report": cagr.sort_values("cagr_3yr_pct", ascending=False).round(2),
        "sharpe_values": full[["scheme_name", "category", "cagr_pct", "volatility_ann_pct", "sharpe_ratio"]].sort_values("sharpe_ratio", ascending=False),
        "sortino_values": full[["scheme_name", "category", "cagr_pct", "downside_dev_pct", "sortino_ratio"]].sort_values("sortino_ratio", ascending=False),
        "alpha_beta": ids.join(ab.round(4)).sort_values("alpha_pct", ascending=False),
        "max_drawdown": ids.join(drawdown.round(2)).sort_values("max_drawdown_pct"),
        "fund_scorecard": score.round(3),
    }
    for name, df in outputs.items():
        df.to_csv(DATA_DIR / f"{name}.csv")
        print(f"Saved {name}.csv: {len(df)} rows")

    names = fund.scheme_name.str.replace(r" - (Regular|Direct)( Plan)?( - Growth)?$", "", regex=True)
    top = list(score.index[:5])
    benchmark_chart(nav, bench, top, names, ab.tracking_error_pct)
    alpha = rolling_alpha(returns[top], n100)
    alpha.round(2).to_csv(DATA_DIR / "rolling_alpha.csv")
    rolling_alpha_chart(alpha, names)
    print("\nTop five by composite score:")
    print(score[["scheme_name", "composite_score"]].head().to_string())


if __name__ == "__main__":
    main()
