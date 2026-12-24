"""Compute Day 4 mutual fund performance, risk, and benchmark-relative metrics."""

import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path("../data/processed") if Path("../data/processed").exists() else Path("data/processed")
DB_PATH = Path("../bluestock_mf.db") if Path("../bluestock_mf.db").exists() else Path("bluestock_mf.db")

TRADING_DAYS = 252
RF_ANNUAL = 0.065  # 6.5% risk-free rate (approx. India 91-day T-bill)
RF_DAILY = (1 + RF_ANNUAL) ** (1 / TRADING_DAYS) - 1

nav_df = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"])
fund_master = pd.read_csv(DATA_DIR / "clean_fund_master.csv")
bench_df = pd.read_csv(DATA_DIR / "clean_benchmark_indices.csv", parse_dates=["date"])

# Prepare benchmark daily returns
nifty = (
    bench_df[bench_df["index_name"] == "NIFTY50"]
    .sort_values("date")
    .drop_duplicates("date")
    .set_index("date")
)
nifty["bench_ret"] = nifty["close_value"].pct_change()


def compute_scheme_metrics(grp: pd.DataFrame, bench: pd.DataFrame, rf_ann=RF_ANNUAL, rf_daily=RF_DAILY):
    g = grp.sort_values("date").set_index("date").copy()
    g["ret"] = g["nav"].pct_change()
    g = g.dropna(subset=["ret"])
    if len(g) < 30:
        return None

    # Return & Volatility
    n_days = len(g)
    cagr = (g["nav"].iloc[-1] / g["nav"].iloc[0]) ** (TRADING_DAYS / n_days) - 1
    vol_ann = g["ret"].std() * np.sqrt(TRADING_DAYS)

    # Downside Deviation & Drawdown
    downside = g.loc[g["ret"] < rf_daily, "ret"] - rf_daily
    downside_dev = np.sqrt((downside ** 2).mean()) * np.sqrt(TRADING_DAYS) if len(downside) > 0 else np.nan

    cum_max = g["nav"].cummax()
    drawdown = (g["nav"] - cum_max) / cum_max
    max_dd = drawdown.min()

    # Risk-Adjusted Ratios
    sharpe = (cagr - rf_ann) / vol_ann if vol_ann > 0 else np.nan
    sortino = (cagr - rf_ann) / downside_dev if downside_dev and downside_dev > 0 else np.nan
    calmar = cagr / abs(max_dd) if max_dd < 0 else np.nan

    # Benchmark-relative (Full Window + Pre-May 2024 Clean Window)
    merged = g[["ret"]].join(bench[["bench_ret"]], how="inner").dropna()

    def bench_stats(df):
        if len(df) < 30 or df["bench_ret"].var() == 0:
            return np.nan, np.nan, np.nan, np.nan
        beta = df["ret"].cov(df["bench_ret"]) / df["bench_ret"].var()
        p_ann = (1 + df["ret"].mean()) ** TRADING_DAYS - 1
        m_ann = (1 + df["bench_ret"].mean()) ** TRADING_DAYS - 1
        alpha = p_ann - (rf_ann + beta * (m_ann - rf_ann))
        active = df["ret"] - df["bench_ret"]
        te = active.std() * np.sqrt(TRADING_DAYS)
        ir = (p_ann - m_ann) / te if te > 0 else np.nan
        return beta, alpha, te, ir

    beta_full, alpha_full, te_full, ir_full = bench_stats(merged)
    beta_clean, alpha_clean, te_clean, ir_clean = bench_stats(merged.loc[: "2024-05-31"])

    return {
        "n_trading_days": n_days,
        "cagr_pct": round(cagr * 100, 2),
        "volatility_ann_pct": round(vol_ann * 100, 2),
        "downside_dev_pct": round(downside_dev * 100, 2) if pd.notna(downside_dev) else np.nan,
        "max_drawdown_pct": round(max_dd * 100, 2),
        "sharpe_ratio": round(sharpe, 3) if pd.notna(sharpe) else np.nan,
        "sortino_ratio": round(sortino, 3) if pd.notna(sortino) else np.nan,
        "calmar_ratio": round(calmar, 3) if pd.notna(calmar) else np.nan,
        "beta_full": round(beta_full, 3) if pd.notna(beta_full) else np.nan,
        "alpha_full_pct": round(alpha_full * 100, 2) if pd.notna(alpha_full) else np.nan,
        "beta_pre_may24": round(beta_clean, 3) if pd.notna(beta_clean) else np.nan,
        "alpha_pre_may24_pct": round(alpha_clean * 100, 2) if pd.notna(alpha_clean) else np.nan,
        "tracking_error_pct": round(te_clean * 100, 2) if pd.notna(te_clean) else np.nan,
        "info_ratio_pre_may24": round(ir_clean, 3) if pd.notna(ir_clean) else np.nan,
    }


rows = []
for code, grp in nav_df.groupby("amfi_code"):
    res = compute_scheme_metrics(grp, nifty)
    if res:
        res["amfi_code"] = code
        rows.append(res)

metrics_df = pd.DataFrame(rows).merge(
    fund_master[["amfi_code", "scheme_name", "fund_house", "category"]],
    on="amfi_code",
    how="left",
)

# Save CSV + push to SQLite for Power BI
out_csv = DATA_DIR / "scheme_metrics_day4.csv"
metrics_df.to_csv(out_csv, index=False)

with sqlite3.connect(DB_PATH) as conn:
    metrics_df.to_sql("fact_scheme_metrics_day4", conn, if_exists="replace", index=False)

print(f"Saved {len(metrics_df)} scheme metrics to {out_csv} and table `fact_scheme_metrics_day4`.")
cols = ["scheme_name", "category", "cagr_pct", "max_drawdown_pct", "sharpe_ratio", "sortino_ratio"]
print("\n--- Top 5 by Sharpe Ratio ---")
print(metrics_df.sort_values("sharpe_ratio", ascending=False).head(5)[cols].to_string(index=False))
print("\n--- Bottom 5 by Sharpe Ratio ---")
print(metrics_df.sort_values("sharpe_ratio", ascending=True).head(5)[cols].to_string(index=False))
