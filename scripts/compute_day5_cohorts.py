"""Compute Day 5 investor cohort retention and SIP behavior analytics."""

import sqlite3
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
DB_PATH = Path("../bluestock_mf.db") if Path("../bluestock_mf.db").exists() else Path("bluestock_mf.db")
CHART_DIR.mkdir(parents=True, exist_ok=True)

tx_df = pd.read_csv(DATA_DIR / "clean_transactions.csv", parse_dates=["transaction_date"])

# Use investor_id if present; otherwise fall back cleanly to pan_number / first matching key
id_col = next((c for c in ["investor_id", "folio_id", "pan_number", "user_id"] if c in tx_df.columns), None)
if id_col is None:
    raise ValueError(f"No investor identifier column found. Available columns: {list(tx_df.columns)}")

tx_df["tx_month"] = tx_df["transaction_date"].dt.to_period("M")

# ------------------------------------------------------------------
# 1. Monthly Cohort Retention Matrix (SIP + All Transactions)
# ------------------------------------------------------------------
cohort_base = tx_df[[id_col, "tx_month"]].drop_duplicates().copy()
cohort_base["cohort_month"] = cohort_base.groupby(id_col)["tx_month"].transform("min")
cohort_base["cohort_index"] = (
    (cohort_base["tx_month"].dt.year - cohort_base["cohort_month"].dt.year) * 12
    + (cohort_base["tx_month"].dt.month - cohort_base["cohort_month"].dt.month)
)

# Keep first 12 months (M0..M11) and last 12 active cohorts for readability
cohort_counts = cohort_base.groupby(["cohort_month", "cohort_index"])[id_col].nunique().reset_index()
cohort_pivot = cohort_counts.pivot(index="cohort_month", columns="cohort_index", values=id_col)
cohort_sizes = cohort_pivot[0]
retention_pct = (cohort_pivot.divide(cohort_sizes, axis=0) * 100).round(1)

# Trim for clean heatmap visualization (most recent 12 cohorts, M0..M11)
ret_plot = retention_pct.iloc[-12:, :12].copy()
ret_plot.index = ret_plot.index.astype(str)

# Save full retention matrix
retention_pct.reset_index().assign(cohort_month=lambda d: d["cohort_month"].astype(str)).to_csv(
    DATA_DIR / "cohort_retention_matrix.csv", index=False
)

# ------------------------------------------------------------------
# 2. SIP Behavior Summary by Age Group & City Tier
# ------------------------------------------------------------------
sip_tx = tx_df[tx_df["transaction_type"] == "SIP"].copy()
inv_sip_stats = sip_tx.groupby(id_col).agg(
    sip_tx_count=("amount_inr", "count"),
    total_sip_inr=("amount_inr", "sum"),
    age_group=("age_group", "first"),
    city_tier=("city_tier", "first"),
).reset_index()
inv_sip_stats["is_repeat_sip"] = inv_sip_stats["sip_tx_count"] >= 2

sip_summary = (
    inv_sip_stats.groupby(["age_group", "city_tier"], as_index=False)
    .agg(
        unique_investors=(id_col, "count"),
        repeat_sip_pct=("is_repeat_sip", lambda s: round(s.mean() * 100, 1)),
        avg_tx_per_investor=("sip_tx_count", lambda s: round(s.mean(), 2)),
        median_total_sip_inr=("total_sip_inr", lambda s: round(s.median(), 0)),
        total_sip_lakh=("total_sip_inr", lambda s: round(s.sum() / 1e5, 2)),
    )
)
sip_summary.to_csv(DATA_DIR / "sip_behavior_summary.csv", index=False)

# Push to SQLite for Power BI
with sqlite3.connect(DB_PATH) as conn:
    retention_pct.reset_index().assign(cohort_month=lambda d: d["cohort_month"].astype(str)).to_sql(
        "fact_cohort_retention", conn, if_exists="replace", index=False
    )
    sip_summary.to_sql("fact_sip_behavior", conn, if_exists="replace", index=False)

# ------------------------------------------------------------------
# Chart 20: Cohort Retention Heatmap (Last 12 Cohorts, M0–M11)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 7))
sns.heatmap(
    ret_plot,
    annot=True,
    fmt=".1f",
    cmap="Purples",
    vmin=0,
    vmax=100,
    linewidths=0.5,
    cbar_kws={"label": "Retention Rate (%)"},
    ax=ax,
)
ax.set_title("Investor Monthly Cohort Retention (%) — Recent 12 Cohorts (M0 to M11)")
ax.set_xlabel("Months Since First Transaction (Cohort Index)")
ax.set_ylabel("Acquisition Cohort Month")
plt.tight_layout()
plt.savefig(CHART_DIR / "20_day5_cohort_retention_heatmap.png", bbox_inches="tight")
plt.close()

# ------------------------------------------------------------------
# Chart 21: SIP Stickiness & Total Volume by Age Group & City Tier
# ------------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5))

sns.barplot(
    data=sip_summary, x="age_group", y="repeat_sip_pct", hue="city_tier",
    palette=["#5B3FD6", "#F97316"], ax=ax1
)
ax1.set_title("Repeat SIP Investor Rate (%) by Age & City Tier")
ax1.set_xlabel("Age Group")
ax1.set_ylabel("Investors with ≥2 SIPs (%)")
ax1.set_ylim(0, min(115, sip_summary["repeat_sip_pct"].max() * 1.2))
ax1.legend(title="City Tier", frameon=True)

sns.barplot(
    data=sip_summary, x="age_group", y="total_sip_lakh", hue="city_tier",
    palette=["#0F9D8A", "#8B5CF6"], ax=ax2
)
ax2.set_title("Total SIP Volume (₹ Lakh) by Age & City Tier")
ax2.set_xlabel("Age Group")
ax2.set_ylabel("Total SIP Amount (₹ Lakh)")
ax2.yaxis.set_major_formatter(mticker.StrMethodFormatter("₹{x:,.0f}L"))
ax2.legend(title="City Tier", frameon=True)

plt.tight_layout()
plt.savefig(CHART_DIR / "21_day5_sip_stickiness_by_tier_age.png", bbox_inches="tight")
plt.close()

print(f"Used investor key: `{id_col}`")
print(f"Saved cohort_retention_matrix.csv, sip_behavior_summary.csv, and Charts 20–21.")
print("\n--- SIP Behavior Summary ---")
print(sip_summary.to_string(index=False))
