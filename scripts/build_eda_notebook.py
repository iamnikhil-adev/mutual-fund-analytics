"""Build notebooks/03_eda_analysis.ipynb with Day 3 EDA visualizations and findings."""

import json
from pathlib import Path

nb_path = Path("notebooks/03_eda_analysis.ipynb")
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
        """# Bluestock Mutual Fund Analytics — Exploratory Data Analysis (EDA)
**Day 3 Deliverable:** Comprehensive visual exploration of NAV trends, AUM growth, SIP inflows, category flows, investor demographics, geography, folio expansion, return correlations, and sector allocations.

All charts are exported at 300 DPI to `reports/charts/` for inclusion in the final report and presentation slides."""
    ),
    code_cell(
        """import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

# Publication-quality styling
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "font.family": "sans-serif",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9,
})
sns.set_theme(style="whitegrid", palette=["#5B3FD6", "#F97316", "#0F9D8A", "#C026D3", "#A78BFA", "#8A6D3B", "#1F1147", "#FDBA74", "#5EEAD4", "#94A3B8"])

DATA_DIR = Path("../data/processed")
if not DATA_DIR.exists():
    DATA_DIR = Path("data/processed")

CHART_DIR = Path("../reports/charts")
if not Path("../reports").exists() and Path("reports").exists():
    CHART_DIR = Path("reports/charts")
CHART_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = Path("../bluestock_mf.db") if Path("../bluestock_mf.db").exists() else Path("bluestock_mf.db")
conn = sqlite3.connect(DB_PATH)
print(f"Connected to SQLite DB: {DB_PATH.name}")
print(f"Charts will be saved to: {CHART_DIR.as_posix()}")"""
    ),
    code_cell(
        """# Load all cleaned datasets from data/processed/
nav_df = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"])
fund_master = pd.read_csv(DATA_DIR / "clean_fund_master.csv")
aum_df = pd.read_csv(DATA_DIR / "clean_aum_by_fund_house.csv", parse_dates=["date"])
sip_df = pd.read_csv(DATA_DIR / "clean_monthly_sip_inflows.csv", parse_dates=["month"])
cat_inflows = pd.read_csv(DATA_DIR / "clean_category_inflows.csv", parse_dates=["month"])
folio_df = pd.read_csv(DATA_DIR / "clean_industry_folio_count.csv", parse_dates=["month"])
holdings_df = pd.read_csv(DATA_DIR / "clean_portfolio_holdings.csv", parse_dates=["portfolio_date"])
tx_df = pd.read_csv(DATA_DIR / "clean_transactions.csv", parse_dates=["transaction_date"])
perf_df = pd.read_csv(DATA_DIR / "clean_performance.csv")
bench_df = pd.read_csv(DATA_DIR / "clean_benchmark_indices.csv", parse_dates=["date"])

print(f"NAV rows: {len(nav_df):,} | Schemes: {nav_df['amfi_code'].nunique()}")
print(f"Transactions: {len(tx_df):,} | Holdings: {len(holdings_df):,}")"""
    ),
    md_cell(
        """## 1. NAV Trend Analysis (2022–2026)
Daily NAV trajectories for all 40 schemes, indexed to Base 100 on their first available date in 2022, highlighting the **2023 Bull Run** and **2024 Market Corrections**."""
    ),
    code_cell(
        """# Normalize each scheme's NAV to Base 100 for fair cross-scheme comparison
nav_sorted = nav_df.sort_values(["amfi_code", "date"]).copy()
nav_sorted["nav_indexed"] = nav_sorted.groupby("amfi_code")["nav"].transform(lambda s: (s / s.iloc[0]) * 100)

fig, ax = plt.subplots(figsize=(13, 6))
for code, grp in nav_sorted.groupby("amfi_code"):
    ax.plot(grp["date"], grp["nav_indexed"], alpha=0.35, linewidth=1.0, color="#5B3FD6")

# Plot equal-weighted average across all 40 schemes
avg_nav = nav_sorted.groupby("date")["nav_indexed"].mean()
ax.plot(avg_nav.index, avg_nav.values, color="#F97316", linewidth=2.4, label="40-Scheme Equal-Weighted Mean")

# Highlight 2023 Bull Run & 2024 Market Corrections
ax.axvspan(pd.Timestamp("2023-04-01"), pd.Timestamp("2023-12-31"), color="#0F9D8A", alpha=0.12, label="2023 Bull Run")
ax.axvspan(pd.Timestamp("2024-10-01"), pd.Timestamp("2024-12-31"), color="#F97316", alpha=0.15, label="2024 Market Correction")

ax.set_title("Daily Indexed NAV Trends Across All 40 Schemes (2022–2026, Base = 100)")
ax.set_xlabel("Date")
ax.set_ylabel("Indexed NAV (Base = 100)")
ax.legend(loc="upper left", frameon=True)
plt.tight_layout()
plt.savefig(CHART_DIR / "01_nav_trends_all_schemes.png", bbox_inches="tight")
plt.show()"""
    ),
    code_cell(
        """# Interactive version (weekly values keep the notebook light)
weekly = nav_sorted.merge(fund_master[["amfi_code", "scheme_name"]], on="amfi_code")
weekly = weekly[weekly["date"].dt.day_of_week == 4]
fig = px.line(weekly, x="date", y="nav_indexed", color="scheme_name", title="Indexed NAV of all 40 schemes (start = 100): click a name to hide or show it")
fig.add_vrect(x0="2023-04-01", x1="2023-12-31", fillcolor="#0F9D8A", opacity=0.12, line_width=0, annotation_text="2023 bull run")
fig.add_vrect(x0="2024-10-01", x1="2024-12-31", fillcolor="#F97316", opacity=0.15, line_width=0, annotation_text="2024 correction")
fig.update_layout(template="plotly_white", height=560, xaxis_title="", yaxis_title="Indexed NAV")
fig.show()"""
    ),
    code_cell(
        """# Chart 2: Category-average indexed NAV vs NIFTY 50 benchmark
nav_cat = nav_sorted.merge(fund_master[["amfi_code", "category"]], on="amfi_code", how="left")
cat_daily = nav_cat.groupby(["date", "category"])["nav_indexed"].mean().reset_index()

nifty = bench_df[bench_df["index_name"] == "NIFTY50"].sort_values("date").copy()
nifty["nifty_indexed"] = (nifty["close_value"] / nifty["close_value"].iloc[0]) * 100

fig, ax = plt.subplots(figsize=(13, 5.5))
for cat, grp in cat_daily.groupby("category"):
    ax.plot(grp["date"], grp["nav_indexed"], linewidth=1.8, label=f"{cat} Funds")
ax.plot(nifty["date"], nifty["nifty_indexed"], color="black", linestyle="--", linewidth=2.0, label="NIFTY 50 Benchmark")

ax.set_title("Category-Average Indexed NAV vs. NIFTY 50 Benchmark (2022–2026)")
ax.set_xlabel("Date")
ax.set_ylabel("Indexed Value (Base = 100)")
ax.legend(loc="upper left", ncol=2, frameon=True)
plt.tight_layout()
plt.savefig(CHART_DIR / "02_nav_vs_nifty50.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 2. AUM Growth by Fund House (2022–2025)
Grouped bar chart of Assets Under Management (AUM) across top fund houses from 2022 to 2025, highlighting **SBI Mutual Fund's dominance at ₹12.5L Cr**."""
    ),
    code_cell(
        """aum_df["year"] = aum_df["date"].dt.year
aum_annual = aum_df.sort_values("date").groupby(["year", "fund_house"], as_index=False).last()
top_houses = (
    aum_annual[aum_annual["year"] == 2025]
    .sort_values("aum_lakh_crore", ascending=False)["fund_house"]
    .tolist()
)

fig, ax = plt.subplots(figsize=(13, 6))
sns.barplot(
    data=aum_annual,
    x="fund_house",
    y="aum_lakh_crore",
    hue="year",
    order=top_houses,
    palette=["#DDD6FE", "#A78BFA", "#5B3FD6", "#F97316"],
    ax=ax,
)
ax.set_title("AUM Growth by Fund House (2022–2025) — SBI Mutual Fund Leads at ₹12.5L Cr")
ax.set_xlabel("Fund House")
ax.set_ylabel("AUM (₹ Lakh Crore)")
plt.xticks(rotation=30, ha="right")
ax.annotate(
    "SBI MF: ₹12.5L Cr\\n(2025 Peak)",
    xy=(0.25, 12.5),
    xytext=(1.1, 10.5),
    arrowprops=dict(arrowstyle="->", color="#C2410C", lw=1.5),
    fontsize=10,
    fontweight="bold",
    color="#C2410C",
)
ax.set_ylim(0, 14.2)
ax.legend(title="Year", frameon=True)
plt.tight_layout()
plt.savefig(CHART_DIR / "03_aum_growth_by_fund_house.png", bbox_inches="tight")
plt.show()"""
    ),
    code_cell(
        """# Chart 4: 2025 AUM & Scheme Count Comparison
aum_2025 = aum_annual[aum_annual["year"] == 2025].sort_values("aum_lakh_crore", ascending=True)
fig, ax = plt.subplots(figsize=(11, 5.5))
bars = ax.barh(aum_2025["fund_house"], aum_2025["aum_lakh_crore"], color="#5B3FD6")
for bar, schemes in zip(bars, aum_2025["num_schemes"]):
    ax.text(
        bar.get_width() + 0.15,
        bar.get_y() + bar.get_height() / 2,
        f"₹{bar.get_width():.2f}L Cr ({schemes} schemes)",
        va="center",
        fontsize=9,
    )
ax.set_xlim(0, aum_2025["aum_lakh_crore"].max() * 1.28)
ax.set_title("2025 AUM & Active Scheme Count by Fund House")
ax.set_xlabel("AUM (₹ Lakh Crore)")
plt.tight_layout()
plt.savefig(CHART_DIR / "04_aum_market_share_2025.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 3. Monthly SIP Inflow Time-Series (Jan 2022 – Dec 2025)
Tracking systematic investment plan (SIP) inflows using Plotly, annotating the **₹31,002 Cr all-time high in Dec 2025**."""
    ),
    code_cell(
        """sip_sorted = sip_df.sort_values("month")
peak_row = sip_sorted.loc[sip_sorted["sip_inflow_crore"].idxmax()]

# Interactive Plotly Chart
fig_sip = px.line(
    sip_sorted,
    x="month",
    y="sip_inflow_crore",
    markers=True,
    title="Monthly SIP Inflows (Jan 2022 – Dec 2025)",
    labels={"month": "Month", "sip_inflow_crore": "SIP Inflow (₹ Crore)"},
)
fig_sip.add_annotation(
    x=peak_row["month"],
    y=peak_row["sip_inflow_crore"],
    text=f"All-Time High: ₹{peak_row['sip_inflow_crore']:,.0f} Cr (Dec 2025)",
    showarrow=True,
    arrowhead=2,
    ax=-80,
    ay=-40,
    font=dict(color="#C2410C", size=12),
)
fig_sip.update_layout(template="plotly_white", height=450)
fig_sip.show()

# High-res Matplotlib PNG export for report/slides
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(sip_sorted["month"], sip_sorted["sip_inflow_crore"], marker="o", markersize=4, linewidth=2.2, color="#5B3FD6")
ax.fill_between(sip_sorted["month"], sip_sorted["sip_inflow_crore"], alpha=0.12, color="#5B3FD6")
ax.annotate(
    f"All-Time High:\\n₹{peak_row['sip_inflow_crore']:,.0f} Cr (Dec 2025)",
    xy=(peak_row["month"], peak_row["sip_inflow_crore"]),
    xytext=(peak_row["month"] - pd.Timedelta(days=380), peak_row["sip_inflow_crore"] - 1000),
    arrowprops=dict(arrowstyle="->", color="#C2410C", lw=1.5),
    fontsize=10,
    fontweight="bold",
    color="#C2410C",
)
ax.set_ylim(0, 34500)
ax.set_title("Monthly SIP Inflows (Jan 2022 – Dec 2025)")
ax.set_xlabel("Month")
ax.set_ylabel("SIP Inflow (₹ Crore)")
ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("₹{x:,.0f}"))
plt.tight_layout()
plt.savefig(CHART_DIR / "05_monthly_sip_inflows.png", bbox_inches="tight")
plt.show()"""
    ),
    code_cell(
        """# Chart 6: Active SIP Accounts & YoY Growth
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
ax1.plot(sip_sorted["month"], sip_sorted["active_sip_accounts_crore"], color="#0F9D8A", linewidth=2.2)
ax1.set_title("Active SIP Accounts (Crore)")
ax1.set_xlabel("Month")
ax1.set_ylabel("Accounts (Crore)")

yoy_valid = sip_sorted.dropna(subset=["yoy_growth_pct"])
ax2.bar(yoy_valid["month"], yoy_valid["yoy_growth_pct"], width=22, color="#F97316", alpha=0.85)
ax2.set_title("SIP Inflow YoY Growth (%)")
ax2.set_xlabel("Month")
ax2.set_ylabel("YoY Growth (%)")
plt.setp(ax1.get_xticklabels(), rotation=35, ha="right")
plt.setp(ax2.get_xticklabels(), rotation=35, ha="right")
plt.tight_layout()
plt.savefig(CHART_DIR / "06_sip_yoy_growth_and_accounts.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 4. Category-Wise Net Inflow Heatmap
Seaborn heatmap with months on the X-axis, fund categories on the Y-axis, and net inflow (₹ Crore) as colour intensity."""
    ),
    code_cell(
        """# Equity-focused categories (excluding Liquid/Short Duration so equity flow patterns are clearly visible)
equity_cats = cat_inflows[~cat_inflows["category"].isin(["Liquid", "Short Duration"])]
cat_pivot = equity_cats.pivot(index="category", columns="month", values="net_inflow_crore")
cat_pivot.columns = [c.strftime("%b %Y") for c in cat_pivot.columns]

fig, ax = plt.subplots(figsize=(14, 6))
sns.heatmap(
    cat_pivot,
    cmap="Purples",
    center=0,
    annot=True,
    fmt=".0f",
    linewidths=0.5,
    cbar_kws={"label": "Net Inflow (₹ Crore)"},
    ax=ax,
)
ax.set_title("Equity & Hybrid Category Monthly Net Inflows (₹ Crore, Excl. Liquid/Short Duration)")
ax.set_xlabel("Month")
ax.set_ylabel("Fund Category")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
plt.savefig(CHART_DIR / "07_category_inflow_heatmap.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 5. Investor Demographics
Age group distribution pie chart, SIP amount box plot by age group, and gender split."""
    ),
    code_cell(
        """# Chart 8: Age Group Distribution Pie Chart
age_counts = tx_df["age_group"].value_counts().sort_index()
fig, ax = plt.subplots(figsize=(7, 6))
ax.pie(
    age_counts.values,
    labels=age_counts.index,
    autopct="%1.1f%%",
    startangle=140,
    colors=["#DDD6FE", "#A78BFA", "#FB923C", "#FED7AA", "#5EEAD4"],
    wedgeprops={"edgecolor": "white", "linewidth": 1.2},
)
ax.set_title("Transactions by Age Group")
plt.tight_layout()
plt.savefig(CHART_DIR / "08_investor_age_distribution_pie.png", bbox_inches="tight")
plt.show()"""
    ),
    code_cell(
        """# Chart 9: SIP Amount Box Plot by Age Group
sip_tx = tx_df[tx_df["transaction_type"] == "SIP"].copy()
age_order = sorted(sip_tx["age_group"].dropna().unique())

fig, ax = plt.subplots(figsize=(10, 5.5))
sns.boxplot(data=sip_tx, x="age_group", y="amount_inr", order=age_order, hue="age_group", hue_order=age_order, legend=False, palette="Purples", showfliers=False, ax=ax)
ax.set_title("SIP Transaction Amount Distribution by Age Group (Outliers Hidden)")
ax.set_xlabel("Age Group")
ax.set_ylabel("SIP Amount (₹)")
ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("₹{x:,.0f}"))
plt.tight_layout()
plt.savefig(CHART_DIR / "09_sip_amount_by_age_boxplot.png", bbox_inches="tight")
plt.show()"""
    ),
    code_cell(
        """# Chart 10: Gender Split
gender_counts = tx_df["gender"].value_counts()
fig, ax = plt.subplots(figsize=(7, 5))
bars = ax.bar(gender_counts.index, gender_counts.values, color=["#5B3FD6", "#F97316", "#7f7f7f"][:len(gender_counts)])
for bar in bars:
    pct = (bar.get_height() / len(tx_df)) * 100
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + bar.get_height() * 0.015, f"{pct:.1f}%", ha="center", fontweight="bold")
ax.set_ylim(0, gender_counts.max() * 1.12)
ax.set_title("Investor Gender Split Across Transactions")
ax.set_xlabel("Gender")
ax.set_ylabel("Transaction Count")
plt.tight_layout()
plt.savefig(CHART_DIR / "10_investor_gender_split.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 6. Geographic Distribution
Horizontal bar chart of SIP amount by state and a T30 vs B30 city-tier pie chart."""
    ),
    code_cell(
        """# Chart 11: Horizontal Bar Chart of SIP Amount by State (Top 12)
state_sip = (
    sip_tx.groupby("state")["amount_inr"]
    .sum()
    .div(1e5)  # in ₹ Lakh
    .sort_values(ascending=True)
    .tail(12)
)

fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(state_sip.index, state_sip.values, color="#5B3FD6")
for bar in bars:
    ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2, f"₹{bar.get_width():,.1f}L", va="center", fontsize=9)
ax.set_xlim(0, state_sip.max() * 1.18)
ax.set_title("Top 12 States by Total SIP Amount (₹ Lakh)")
ax.set_xlabel("Total SIP Amount (₹ Lakh)")
plt.tight_layout()
plt.savefig(CHART_DIR / "11_sip_amount_by_state.png", bbox_inches="tight")
plt.show()"""
    ),
    code_cell(
        """# Chart 12: T30 vs B30 City-Tier Pie Chart
tier_counts = tx_df["city_tier"].value_counts()
fig, ax = plt.subplots(figsize=(6.5, 6))
ax.pie(
    tier_counts.values,
    labels=tier_counts.index,
    autopct="%1.1f%%",
    startangle=90,
    colors=["#A78BFA", "#FB923C"],
    wedgeprops={"edgecolor": "white", "linewidth": 1.5},
)
ax.set_title("Transaction Share: T30 vs. B30 Cities")
plt.tight_layout()
plt.savefig(CHART_DIR / "12_t30_vs_b30_city_tier_pie.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 7. Industry Folio Count Growth (Jan 2022 – Dec 2025)
Plotly line chart tracking total folios from **13.26 Cr (Jan 2022)** to **26.12 Cr (Dec 2025)**, marking key milestones."""
    ),
    code_cell(
        """folio_sorted = folio_df.sort_values("month")
fig_folio = px.line(
    folio_sorted,
    x="month",
    y="total_folios_crore",
    markers=True,
    title="Industry Folio Count Growth (Jan 2022 – Dec 2025)",
    labels={"month": "Month", "total_folios_crore": "Total Folios (Crore)"},
)
for milestone in [15, 20, 25]:
    idx = (folio_sorted["total_folios_crore"] - milestone).abs().idxmin()
    row = folio_sorted.loc[idx]
    fig_folio.add_annotation(
        x=row["month"],
        y=row["total_folios_crore"],
        text=f"{row['total_folios_crore']:.2f} Cr",
        showarrow=True,
        arrowhead=2,
        ay=-30,
    )
fig_folio.update_layout(template="plotly_white", height=450)
fig_folio.show()

# PNG export
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(folio_sorted["month"], folio_sorted["total_folios_crore"], color="#8B5CF6", linewidth=2.4, marker="o", markersize=4)
ax.set_title("Industry Folio Count Growth (13.26 Cr in Jan 2022 → 26.12 Cr in Dec 2025)")
ax.set_xlabel("Month")
ax.set_ylabel("Total Folios (Crore)")
plt.tight_layout()
plt.savefig(CHART_DIR / "13_folio_count_growth.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 8. NAV Return Correlation Matrix (10 Selected Funds)
Pairwise correlation heatmap of daily returns across 10 representative schemes."""
    ),
    code_cell(
        """top10_codes = perf_df.sort_values("aum_crore", ascending=False)["amfi_code"].head(10).tolist()
nav_top10 = nav_df[nav_df["amfi_code"].isin(top10_codes)].merge(
    fund_master[["amfi_code", "scheme_name"]], on="amfi_code", how="left"
)
nav_top10["short_name"] = nav_top10["scheme_name"].str.replace(" - Regular Plan - Growth", "", regex=False).str.slice(0, 28)
ret_pivot = nav_top10.pivot(index="date", columns="short_name", values="daily_return_pct")
corr_matrix = ret_pivot.corr()

fig, ax = plt.subplots(figsize=(11, 8.5))
sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="PuOr_r", center=0, linewidths=0.5, ax=ax)
ax.set_title("Pairwise Daily Return Correlation Matrix (Top 10 Funds by AUM)")
plt.xticks(rotation=35, ha="right")
plt.tight_layout()
plt.savefig(CHART_DIR / "14_nav_return_correlation_matrix.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 9. Sector Allocation Donut Chart
Aggregate sector weights from `clean_portfolio_holdings.csv` across all equity funds."""
    ),
    code_cell(
        """equity_codes = fund_master[fund_master["category"] == "Equity"]["amfi_code"].unique()
eq_holdings = holdings_df[holdings_df["amfi_code"].isin(equity_codes)]
if eq_holdings.empty:
    eq_holdings = holdings_df

sector_weights = eq_holdings.groupby("sector")["weight_pct"].sum().sort_values(ascending=False)
top_sectors = sector_weights.head(8)
if len(sector_weights) > 8:
    top_sectors["Others"] = sector_weights.iloc[8:].sum()

fig, ax = plt.subplots(figsize=(8, 7))
wedges, texts, autotexts = ax.pie(
    top_sectors.values,
    labels=top_sectors.index,
    colors=["#A78BFA", "#FB923C", "#5EEAD4", "#F0ABFC", "#C4B5FD", "#FED7AA", "#99F6E4", "#E9D5FF", "#CBD5E1"],
    autopct="%1.1f%%",
    startangle=140,
    pctdistance=0.8,
    wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 1.5},
)
ax.set_title("Aggregate Equity Sector Allocation (Donut Chart)")
plt.tight_layout()
plt.savefig(CHART_DIR / "15_sector_allocation_donut.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 10. Risk-Return & Performance Snapshot (Bonus Chart)"""
    ),
    code_cell(
        """fig, ax = plt.subplots(figsize=(10, 6))
sns.scatterplot(
    data=perf_df,
    x="std_dev_ann_pct",
    y="return_3yr_pct",
    hue="category",
    size="aum_crore",
    sizes=(60, 500),
    alpha=0.8,
    ax=ax,
)
ax.set_title("3-Year Annualized Return vs. Volatility (Sized by AUM)")
ax.set_xlabel("Annualized Standard Deviation (%)")
ax.set_ylabel("3-Year Return (%)")
ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", frameon=True)
plt.tight_layout()
plt.savefig(CHART_DIR / "16_risk_return_scatter.png", bbox_inches="tight")
plt.show()"""
    ),
    md_cell(
        """## 11. 10 Key EDA Findings
1. **Growth With a Wide Spread:** The average scheme roughly doubled between January 2022 and May 2026. Equity schemes gained about **21.7% in 2023** and a slower **15.0% in 2024**, and results differ widely between schemes (see `01_nav_trends_all_schemes.png`).
2. **Benchmark Divergence & Data Check:** Equity fund categories climbed steadily through 2022–2026, whereas the `NIFTY50` series in `clean_benchmark_indices.csv` peaks in mid-2024 (~160 indexed) before reverting toward ~105 by 2026—warranting a data-quality check on post-2024 benchmark values (see `02_nav_vs_nifty50.png`).
3. **SBI Mutual Fund Dominance:** **SBI Mutual Fund** maintained the largest AUM among all fund houses from 2022 to 2025, reaching **₹12.5L Cr** in 2025 (see `03_aum_growth_by_fund_house.png`).
4. **Record SIP Momentum:** Monthly SIP inflows more than doubled from Jan 2022 to an all-time high of **₹31,002 Cr in Dec 2025** (see `05_monthly_sip_inflows.png`).
5. **Expanding Retail Participation:** Active SIP accounts grew in tandem with positive YoY inflow growth throughout 2022–2025 (see `06_sip_yoy_growth_and_accounts.png`).
6. **Cyclical Equity Category Flows:** Excluding high-volume Liquid/Short Duration funds, the category inflow heatmap reveals distinct monthly net inflow shifts across **Large Cap, Flexi Cap, Mid Cap, and Small Cap** categories (see `07_category_inflow_heatmap.png`).
7. **Prime Working-Age Volume, Consistent Ticket Size:** Transaction volume is driven by investors aged **26–35 (41.1%)** and **36–45 (24.9%)**, while the median SIP ticket size remains consistent (~₹5,000) across all age brackets (see `08_investor_age_distribution_pie.png` and `09_sip_amount_by_age_boxplot.png`).
8. **Evenly Spread SIP Demand & B30 Reach:** **Madhya Pradesh (₹206.8 lakh)** leads SIP value and **Maharashtra (₹164.5 lakh)** is lowest, a gap of only 26%, which reflects synthetic investor data. **B30 cities** produce 33.7% of transactions (see `11_sip_amount_by_state.png` and `12_t30_vs_b30_city_tier_pie.png`).
9. **Folio Base Doubled:** Total industry folios nearly doubled from **13.26 Cr (Jan 2022)** to **26.12 Cr (Dec 2025)**, crossing the 15 Cr, 20 Cr, and 25 Cr milestones (see `13_folio_count_growth.png`).
10. **No Correlation Between Funds & Banking-Led Holdings:** Daily returns of the ten largest schemes are **uncorrelated (all pairs near zero)**, unlike real equity funds, which shows each NAV series was simulated separately. Combined holdings are led by **Banking (19.2%), IT (13.4%) and Pharma (12.0%)** (see `14_nav_return_correlation_matrix.png` and `15_sector_allocation_donut.png`)."""
    ),
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.11",
        },
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print(f"Wrote {nb_path} with {len(cells)} cells.")
