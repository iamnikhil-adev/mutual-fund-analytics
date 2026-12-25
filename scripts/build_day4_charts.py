"""Generate Day 4 Sharpe/Sortino, efficient frontier, and drawdown charts."""

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "font.family": "sans-serif",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
})
sns.set_theme(style="whitegrid")

DATA_DIR = Path("../data/processed") if Path("../data/processed").exists() else Path("data/processed")
CHART_DIR = Path("../reports/charts") if Path("../reports").exists() else Path("reports/charts")
CHART_DIR.mkdir(parents=True, exist_ok=True)

metrics_df = pd.read_csv(DATA_DIR / "scheme_metrics_day4.csv")
nav_df = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"])

# Clean short scheme names for labels
metrics_df["short_name"] = (
    metrics_df["scheme_name"]
    .str.replace(" - Regular Plan - Growth", "", regex=False)
    .str.replace(" - Direct Plan - Growth", " (Dir)", regex=False)
    .str.replace(" - Regular - Growth", "", regex=False)
    .str.replace(" - Direct - Growth", " (Dir)", regex=False)
)

# ------------------------------------------------------------------
# Chart 17: Top 10 & Bottom 10 Sharpe vs. Sortino Leaderboard
# ------------------------------------------------------------------
top10 = metrics_df.sort_values("sharpe_ratio", ascending=False).head(10)
bot10 = metrics_df.sort_values("sharpe_ratio", ascending=True).head(10)
lead_df = pd.concat([top10, bot10]).sort_values("sharpe_ratio", ascending=True)

y = np.arange(len(lead_df))
height = 0.38

fig, ax = plt.subplots(figsize=(12, 8.5))
ax.barh(y - height / 2, lead_df["sharpe_ratio"], height, label="Sharpe Ratio", color="#5B3FD6")
ax.barh(y + height / 2, lead_df["sortino_ratio"], height, label="Sortino Ratio", color="#F97316", alpha=0.85)
ax.axvline(0, color="black", linewidth=0.9, linestyle="--")

ax.set_yticks(y)
ax.set_yticklabels(lead_df["short_name"], fontsize=9.5)
ax.set_title("Risk-Adjusted Performance: Top 10 & Bottom 10 Schemes (Sharpe vs. Sortino)")
ax.set_xlabel("Ratio Value (Rf = 6.5% p.a.)")
ax.legend(loc="lower right", frameon=True)
plt.tight_layout()
plt.savefig(CHART_DIR / "17_day4_sharpe_sortino_leaderboard.png", bbox_inches="tight")
plt.close()

# ------------------------------------------------------------------
# Chart 18: Efficient Frontier (Volatility vs. CAGR, Colored by Sharpe)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(11.5, 6.5))
for cat, marker in [("Equity", "o"), ("Debt", "s")]:
    sub = metrics_df[metrics_df["category"] == cat]
    sc = ax.scatter(
        sub["volatility_ann_pct"],
        sub["cagr_pct"],
        c=sub["sharpe_ratio"],
        cmap="PuOr_r",
        vmin=-0.6,
        vmax=1.6,
        s=110,
        marker=marker,
        edgecolor="black",
        linewidth=0.6,
        label=cat,
        alpha=0.9,
    )

# Annotate top 3 Sharpe & steepest drawdown outliers
# The top two sit at almost the same CAGR, so the first label goes left and the second below.
offsets = [((-8, 4), "right"), ((-4, -16), "center"), ((-8, 6), "right")]
for (xytext, ha), (_, r) in zip(offsets, metrics_df.sort_values("sharpe_ratio", ascending=False).head(3).iterrows()):
    ax.annotate(r["short_name"], (r["volatility_ann_pct"], r["cagr_pct"]),
                xytext=xytext, ha=ha, textcoords="offset points", fontsize=8.5, fontweight="bold")

cbar = plt.colorbar(sc, ax=ax)
cbar.set_label("Sharpe Ratio")
ax.axhline(6.5, color="gray", linestyle="--", linewidth=1, label="Risk-Free Rate (6.5%)")
ax.set_title("Efficient Frontier View: Annualized Volatility vs. CAGR (40 Schemes)")
ax.set_xlabel("Annualized Volatility (%)")
ax.set_ylabel("CAGR (%)")
ax.legend(loc="upper left", frameon=True)
plt.tight_layout()
plt.savefig(CHART_DIR / "18_day4_efficient_frontier.png", bbox_inches="tight")
plt.close()

# ------------------------------------------------------------------
# Chart 19: Underwater Drawdown Curves (Top 3 Sharpe vs. Deepest 2)
# ------------------------------------------------------------------
focus_codes = (
    metrics_df.sort_values("sharpe_ratio", ascending=False)["amfi_code"].head(3).tolist()
    + metrics_df.sort_values("max_drawdown_pct", ascending=True)["amfi_code"].head(2).tolist()
)
name_map = dict(zip(metrics_df["amfi_code"], metrics_df["short_name"]))

fig, ax = plt.subplots(figsize=(13, 6))
for code in focus_codes:
    sub = nav_df[nav_df["amfi_code"] == code].sort_values("date").copy()
    sub["dd_pct"] = ((sub["nav"] - sub["nav"].cummax()) / sub["nav"].cummax()) * 100
    ax.plot(sub["date"], sub["dd_pct"], linewidth=1.6, label=name_map[code])

ax.axhline(0, color="black", linewidth=0.8)
ax.set_title("Underwater Drawdown Curves: Top 3 Sharpe vs. Steepest 2 Drawdowns")
ax.set_xlabel("Date")
ax.set_ylabel("Drawdown from Peak (%)")
ax.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
ax.legend(loc="lower left", frameon=True)
plt.tight_layout()
plt.savefig(CHART_DIR / "19_day4_drawdown_curves.png", bbox_inches="tight")
plt.close()

print("Saved Charts 17, 18, and 19 to", CHART_DIR.resolve())
