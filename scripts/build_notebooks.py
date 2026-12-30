"""Build notebooks 01, 02, 04 and 05. Notebook 03 has its own builder, build_eda_notebook.py.

Execute them afterwards with: jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
"""

import json
from pathlib import Path

SETUP = """import os, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "scripts"))
pd.set_option("display.max_columns", 30, "display.width", 160)
DATA = Path("data/processed")"""

INGESTION = [
    ("md", """# Data Ingestion
Loads the ten supplied datasets, checks their structure, confirms that scheme codes line up, and inspects the live NAV files from mfapi.in."""),
    ("code", SETUP),
    ("md", "## 1. The ten supplied datasets"),
    ("code", """files = {p.name.split("-")[-1]: p for p in sorted(Path("data/raw").glob("*.csv")) if not p.name.startswith("mfapi")}
raw = {name: pd.read_csv(path) for name, path in files.items()}
overview = pd.DataFrame([{"dataset": n, "rows": len(d), "columns": d.shape[1], "duplicates": d.duplicated().sum(), "empty cells": d.isna().sum().sum()} for n, d in raw.items()]).set_index("dataset").sort_index()
print(f"{len(raw)} files, {overview.rows.sum():,} rows")
overview"""),
    ("md", "The only empty cells are 12 SIP growth values for 2022, where there is no earlier year to compare with."),
    ("md", "## 2. Structure of each dataset"),
    ("code", """for name in sorted(raw):
    print(f"\\n{name}")
    print(raw[name].dtypes.astype(str).to_string())
    display(raw[name].head(2))"""),
    ("md", "## 3. Exploring the fund master"),
    ("code", """master_df = raw["01_fund_master.csv"]
for column in ["fund_house", "category", "sub_category", "plan", "risk_category", "sebi_category_code"]:
    print(f"{column} ({master_df[column].nunique()}): {', '.join(sorted(master_df[column].unique()))}\\n")
print(f"AMFI codes are {master_df.amfi_code.astype(str).str.len().unique()[0]}-digit numbers, from {master_df.amfi_code.min()} to {master_df.amfi_code.max()}")"""),
    ("md", "Each AMFI code should identify one plan and option of one scheme, so the Regular and Direct plans of a fund have different codes."),
    ("md", "## 4. Do the scheme codes match between files?"),
    ("code", """master, nav = set(raw["01_fund_master.csv"].amfi_code), set(raw["02_nav_history.csv"].amfi_code)
print("In the fund master but without NAV:", master - nav or "none")
print("With NAV but not in the fund master:", nav - master or "none")"""),
    ("md", """## 5. Live NAV files from mfapi.in
The brief lists six codes to fetch. This compares the fund each code should return with the fund mfapi.in returned."""),
    ("code", """from live_nav_fetch import KEY_SCHEMES, same_fund
rows = []
for label, (brief_code, correct_code, current_name) in KEY_SCHEMES.items():
    returned = pd.read_csv(f"data/raw/mfapi_{brief_code}.csv", nrows=1).scheme_name[0]
    rows.append({"name in brief": label, "brief code": brief_code, "returned": returned, "same fund": same_fund(current_name, returned),
                 "correct code": correct_code, "correct fund": pd.read_csv(f"data/raw/mfapi_{correct_code}.csv", nrows=1).scheme_name[0]})
pd.DataFrame(rows).set_index("brief code")"""),
    ("md", "Five of the six codes belong to a different fund. The sixth, 118632, is the right fund but the Direct plan. The correct funds were found by name and saved as `mfapi_key_schemes.csv`. Most have since been renamed from Bluechip or Top 100 to Large Cap."),
    ("md", "## 6. Are the 40 codes in the fund master real?"),
    ("code", """codes = pd.read_csv(DATA / "scheme_code_check.csv", keep_default_na=False)
display(codes.status.value_counts().to_frame())
codes.head(8)"""),
    ("md", "Only one of the 40 codes returns the fund and plan it is listed under. The codes still work as keys inside this dataset, because every file uses them consistently, but they must not be used to join real AMFI data."),
    ("md", """## 7. Data quality summary
- **Complete:** ten files, 87,533 rows, no duplicate rows. The only empty cells are 12 SIP growth values for 2022.
- **Consistent:** every scheme code in the fund master has NAV history, and the reverse.
- **Not real identifiers:** 32 of 40 scheme codes belong to a different fund on mfapi.in, and 6 do not exist there.
- **Simulated:** NAV history starts from real values and is simulated forward. Investor transactions are synthetic."""),
]

CLEANING = [
    ("md", """# Data Cleaning and Database Load
Runs the cleaning rules, compares raw and clean data, and confirms that the SQLite database holds every row."""),
    ("code", SETUP + "\nimport sqlite3\nimport clean_nav, clean_performance, clean_transactions, clean_reference_data"),
    ("md", """## 1. Run the cleaning steps
- **NAV:** reject unreadable dates and NAV of zero or less, drop duplicates, fill missing NAV publication days forward, then calculate returns.
- **Transactions:** standardise type and KYC status, keep amounts above zero, drop duplicates.
- **Performance:** check numeric fields, flag negative Sharpe ratios and expense ratios outside 0.1% to 2.5%.
- **Reference data:** check dates and remove duplicate keys."""),
    ("code", "clean_nav.main()"),
    ("code", "clean_transactions.main()"),
    ("code", "clean_performance.main()"),
    ("code", "clean_reference_data.main()"),
    ("md", "## 2. Do the rules work on bad data?\nThe supplied files are already clean, so this small example shows what the NAV rules do with a duplicate, a missing day and an invalid value."),
    ("code", """bad = pd.DataFrame({"date": ["2024-01-23", "2024-01-24", "2024-01-24", "2024-01-25", "2024-01-30"], "nav": [100, 101, 102, -5, 103]})
bad["date"] = pd.to_datetime(bad.date)
fixed = bad[bad.nav > 0].drop_duplicates("date", keep="last").set_index("date").reindex(clean_nav.nav_calendar(bad.date.min(), bad.date.max()))
fixed["nav"] = fixed.nav.ffill()
fixed["daily_return_pct"] = fixed.nav.pct_change() * 100
fixed"""),
    ("md", "The duplicate keeps its last value, and the negative NAV on 25 January is removed first. 25 and 29 January are then filled from 24 January with a 0% return. 26 January is Republic Day, a market holiday, so no value is made up for it."),
    ("md", "## 3. Row counts in the database"),
    ("code", """tables = {"dim_fund": "clean_fund_master", "fact_nav": "clean_nav", "fact_transactions": "clean_transactions", "fact_performance": "clean_performance", "fact_portfolio": "clean_portfolio_holdings", "fact_aum": "clean_aum_by_fund_house", "fact_sip_industry": "clean_monthly_sip_inflows", "fact_category_inflows": "clean_category_inflows", "fact_folio_count": "clean_industry_folio_count", "fact_benchmarks": "clean_benchmark_indices"}
with sqlite3.connect("bluestock_mf.db") as db:
    counts = pd.DataFrame([{"table": t, "clean csv": len(pd.read_csv(DATA / f"{c}.csv")), "database": db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]} for t, c in tables.items()]).set_index("table")
    print("Foreign-key errors:", len(db.execute("PRAGMA foreign_key_check").fetchall()))
counts["match"] = counts["clean csv"] == counts["database"]
counts"""),
]

PERFORMANCE = [
    ("md", r"""# Fund Performance Analytics
Calculates return, risk and benchmark measures from daily NAV, then ranks all 40 schemes.

| Measure | Formula |
|---|---|
| Daily return | $NAV_t / NAV_{t-1} - 1$ |
| CAGR | $(NAV_{end}/NAV_{start})^{1/n} - 1$, with $n$ = trading days / 252 |
| Sharpe | $(CAGR - 6.5\%) / (\sigma_{daily}\sqrt{252})$ |
| Sortino | $(CAGR - 6.5\%) / (\sigma_{negative\ days}\sqrt{252})$ |
| Alpha, beta | OLS on Nifty 100: beta = slope, alpha = intercept × 252 |
| Maximum drawdown | $\min(NAV / \text{running max} - 1)$ |
| Score (0–100) | 30% 3-year return + 25% Sharpe + 20% alpha + 15% expense ratio (inverse) + 10% drawdown, each as a rank |"""),
    ("code", SETUP + """
import matplotlib.pyplot as plt
import compute_metrics as cm
fund = pd.read_csv(DATA / "clean_fund_master.csv").set_index("amfi_code")
nav = pd.read_csv(DATA / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
bench = pd.read_csv(DATA / "clean_benchmark_indices.csv", parse_dates=["date"]).pivot(index="date", columns="index_name", values="close_value")
returns = nav.pct_change().dropna()
print(f"{returns.shape[1]} schemes, {len(returns):,} daily returns each, {nav.index[0]:%d %b %Y} to {nav.index[-1]:%d %b %Y}")"""),
    ("md", "## 1. Daily returns"),
    ("code", """ax = returns.stack().mul(100).hist(bins=120, figsize=(10, 3.6), color="#5B3FD6")
ax.set(title="Distribution of daily returns, all schemes (%)", xlabel="Daily return %", ylabel="Days")
plt.show()
returns.describe().T[["mean", "std", "min", "max"]].mul(100).join(fund.sub_category).groupby("sub_category").mean().round(3).sort_values("std", ascending=False)"""),
    ("md", "## 2. CAGR over one, three and five years\nOne year is 252 trading days, as the brief asks. The data covers 1,150 days, so the five-year column is empty by design."),
    ("code", 'pd.read_csv(DATA / "cagr_report.csv").head(10)'),
    ("md", "## 3. Sharpe and Sortino"),
    ("code", """sharpe = pd.read_csv(DATA / "sharpe_values.csv")
display(sharpe.head(5), pd.read_csv(DATA / "sortino_values.csv").head(5))
# Independent check of the leading scheme, calculated directly from NAV
code = sharpe.amfi_code[0]
n = nav[code].iloc[1:]
growth = (n.iloc[-1] / n.iloc[0]) ** (252 / len(n)) - 1
print(f"Recalculated Sharpe for {code}: {(growth - 0.065) / (returns[code].std() * 252 ** 0.5):.3f} (saved: {sharpe.sharpe_ratio[0]})")"""),
    ("md", "## 4. Alpha, beta and tracking error against Nifty 100"),
    ("code", """ab = pd.read_csv(DATA / "alpha_beta.csv").set_index("amfi_code")
print(f"Largest R-squared: {ab.r_squared.max():.4f}")
print(f"Betas different from zero at the 5% level: {(ab.p_value_beta < 0.05).sum()} of {len(ab)}")
ab.head(5)"""),
    ("md", "**Reading this result:** the index explains almost none of any fund's movement, because the NAV and index series were simulated separately. The formulas are correct, but alpha and beta should not be used to choose funds until real data is connected."),
    ("md", "## 5. Maximum drawdown and when it happened"),
    ("code", 'pd.read_csv(DATA / "max_drawdown.csv").head(8)'),
    ("md", "## 6. Fund scorecard"),
    ("code", """score = pd.read_csv(DATA / "fund_scorecard.csv").set_index("rank")
display(score.head(10), score.tail(5))"""),
    ("md", "### Best and worst scheme in each category"),
    ("code", """by_cat = score.reset_index().merge(fund.sub_category, left_on="amfi_code", right_index=True)
groups = by_cat.groupby("sub_category")
pd.DataFrame({"schemes": groups.size(), "best": groups.scheme_name.first(), "best score": groups.composite_score.first(), "worst": groups.scheme_name.last(), "worst score": groups.composite_score.last()})[lambda d: d.schemes > 1]"""),
    ("md", "## 7. Top five funds against the benchmarks"),
    ("code", """from IPython.display import Image
Image("reports/charts/benchmark_chart.png", width=900)"""),
    ("md", "## 8. Rolling 3-month alpha\nThe alpha regression from section 4, refitted on each trailing window of 63 trading days for the five highest-scoring funds."),
    ("code", """rolling = pd.read_csv(DATA / "rolling_alpha.csv", index_col="date", parse_dates=True).rename(columns=lambda c: fund.scheme_name[int(c)])
display(Image("reports/charts/rolling_alpha_chart.png", width=900))
pd.DataFrame({"lowest %": rolling.min(), "average %": rolling.mean(), "highest %": rolling.max(), "windows above zero %": (rolling > 0).mean() * 100}).round(1)"""),
    ("md", "**Reading this result:** all five funds swing from large losses to large gains against the index within months, so one quarter says little about skill. As in section 4, these values cannot support a fund choice until real data is connected."),
]

ADVANCED = [
    ("md", """# Advanced Analytics and Risk
Tail risk, rolling Sharpe, investor cohorts, SIP continuity, sector concentration, anomalies, and forward-looking models."""),
    ("code", SETUP + """
from IPython.display import Image
import compute_day6_analytics as d6
fund = pd.read_csv(DATA / "clean_fund_master.csv").set_index("amfi_code")
nav = pd.read_csv(DATA / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
tx = pd.read_csv(DATA / "clean_transactions.csv", parse_dates=["transaction_date"])
returns = nav.pct_change().dropna()"""),
    ("md", "## 1. Value at Risk and Conditional VaR (95%, one day)"),
    ("code", """risk = d6.var_cvar(returns).join(fund[["scheme_name", "sub_category"]])
display(risk.sort_values("var_95_daily").head(5))
risk.groupby("sub_category")[["var_95_daily", "cvar_95_daily"]].mean().mul(100).round(2).sort_values("var_95_daily")"""),
    ("md", "## 2. Rolling 90-day Sharpe"),
    ("code", 'Image("reports/charts/rolling_sharpe_chart.png", width=900)'),
    ("md", "## 3. Investor cohorts"),
    ("code", "d6.cohort_table(tx, fund.scheme_name)"),
    ("md", "## 4. SIP continuity"),
    ("code", """sip = d6.sip_continuity(tx[tx.transaction_type == "SIP"])
print(sip.status.value_counts().to_string())
sip.avg_gap_days.describe().round(1)"""),
    ("md", "## 5. Sector concentration"),
    ("code", """display(d6.sector_hhi(pd.read_csv(DATA / "clean_portfolio_holdings.csv")).to_frame().join(fund.scheme_name).head(5))
Image("reports/charts/sector_hhi.png", width=750)"""),
    ("md", "## 6. Statistical anomalies"),
    ("code", 'pd.read_csv(DATA / "anomalies.csv").head(10)'),
    ("md", "## 7. Five-year projection, portfolio optimisation and risk-grade model"),
    ("code", """display(pd.read_csv(DATA / "monte_carlo_summary.csv"), pd.read_csv(DATA / "optimal_portfolios.csv"), pd.read_csv(DATA / "risk_model_results.csv"))
display(Image("reports/charts/monte_carlo_projection.png", width=800), Image("reports/charts/efficient_frontier.png", width=750))"""),
    ("md", """## Five insights
1. **Small caps carry the most tail risk.** SBI Small Cap (Direct) has the worst one-day VaR at -2.69%, and average small-cap VaR is 1.8 times that of large caps.
2. **Losses beyond VaR follow a normal pattern.** Equity CVaR is about 1.26 times VaR, close to the 1.25 expected from a normal distribution. Real funds usually have fatter tails.
3. **The 2024 cohort holds nearly all SIP value** because it has 4,624 SIP investors against 138 in 2025. The 2025 cohort has the higher average SIP.
4. **The 35-day SIP rule flags almost everyone.** Only 2.2% of investors with six or more SIPs are on track, and the median gap is about 65 days, so the rule needs tiers.
5. **Concentration is not limited to small funds.** Axis Bluechip, a large-cap fund, has the highest sector HHI (0.297), equal to about 3.4 equal-sized sectors."""),
]


def write(name: str, cells: list) -> None:
    def cell(i: int, kind: str, text: str) -> dict:
        base = {"cell_type": "markdown" if kind == "md" else "code", "id": f"cell-{i:02d}", "metadata": {}, "source": text.splitlines(keepends=True)}
        return base if kind == "md" else {**base, "execution_count": None, "outputs": []}

    nb = {"cells": [cell(i, *c) for i, c in enumerate(cells)], "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}}
    path = Path("notebooks") / f"{name}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {path} ({len(cells)} cells)")


if __name__ == "__main__":
    write("01_data_ingestion", INGESTION)
    write("02_data_cleaning", CLEANING)
    write("04_performance_analytics", PERFORMANCE)
    write("05_advanced_analytics", ADVANCED)
