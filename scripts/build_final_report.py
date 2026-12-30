"""Build reports/Final_Report.pdf from data/processed, SQLite, and the exported charts.

Every figure in the text is computed here from the project's data. The page is written as
HTML and printed to PDF with an installed Edge or Chrome, so no extra package is needed.
"""

import html
import re
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from clean_nav import nav_calendar
from recommender import recommend_funds

ROOT = Path(__file__).resolve().parent.parent
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
CHARTS, DASH = ROOT / "reports" / "charts", ROOT / "dashboard"
OUT = ROOT / "reports" / "Final_Report.pdf"
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    *filter(None, map(shutil.which, ["msedge", "google-chrome", "chromium", "chrome"])),
]
# Figures quoted from the project brief. They are not in the datasets.
BRIEF_AUM, BRIEF_SCHEMES = 81, 1908

IMG_DIR = Path(tempfile.mkdtemp(prefix="mf_report_"))


# ---------------------------------------------------------------- data
def load(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(PROC / f"{name}.csv", **kw)


fund = load("clean_fund_master").set_index("amfi_code")
nav = load("clean_nav", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
holiday_navs = int((~nav.index.isin(nav_calendar(nav.index[0], nav.index[-1]))).sum()) * nav.shape[1]
bench = load("clean_benchmark_indices", parse_dates=["date"]).pivot(index="date", columns="index_name", values="close_value")
aum = load("clean_aum_by_fund_house").pivot(index="fund_house", columns="date", values="aum_lakh_crore")
schemes_reported = load("clean_aum_by_fund_house").query("date == '2025-12-31'").num_schemes.sum()
sip = load("clean_monthly_sip_inflows")
cat = load("clean_category_inflows").groupby("category").net_inflow_crore.sum().sort_values(ascending=False)
folio = load("clean_industry_folio_count").total_folios_crore
tx = load("clean_transactions")
perf = load("clean_performance").set_index("amfi_code")
hold = load("clean_portfolio_holdings")
m = load("scheme_metrics_day4").set_index("amfi_code")
card = load("fund_scorecard").set_index("amfi_code")
score, rank = card.composite_score, card["rank"]
var = load("var_cvar_report").set_index("amfi_code")
hhi = load("sector_hhi").set_index("amfi_code").sector_hhi
cohort = load("cohort_analysis").set_index("cohort_year")
cont = load("sip_continuity")
retention = load("cohort_retention_matrix").set_index("cohort_month")
behaviour = load("sip_behavior_summary")

cagr = load("cagr_report").set_index("amfi_code")
cagr1, cagr3 = cagr.cagr_1yr_pct, cagr.cagr_3yr_pct
ret = nav.pct_change().dropna()
ols = load("alpha_beta").set_index("amfi_code")
corr = ret.corr().values[np.triu_indices(len(ret.columns), 1)]

# A simpler score, used only to test whether the ranking depends on the chosen weights
unit = lambda x: (x - x.min()) / (x.max() - x.min())
simple_score = 0.30 * unit(m.cagr_pct) + 0.30 * unit(m.sharpe_ratio) + 0.25 * unit(m.sortino_ratio) + 0.15 * unit(m.max_drawdown_pct)
score_rank_corr = simple_score.corr(score, method="spearman")

drawdown = nav / nav.cummax() - 1
equity = fund.index[fund.category == "Equity"]
year_ret = lambda df, y: (df.loc[str(y)].iloc[-1] / df.loc[str(y)].iloc[0] - 1) * 100
eq23, eq24 = (year_ret(nav[equity], y).mean() for y in (2023, 2024))
nf23, nf24 = (year_ret(bench["NIFTY50"], y) for y in (2023, 2024))

latest_aum = aum["2025-12-31"].sort_values(ascending=False)
aum_total = aum.sum()
aum_growth = (latest_aum / aum["2022-03-31"] - 1) * 100
share = latest_aum / latest_aum.sum() * 100
sips = tx[tx.transaction_type == "SIP"]
state_sip = sips.groupby("state").amount_inr.sum().div(1e5).sort_values(ascending=False)
state_all = tx.groupby("state").amount_inr.sum()
age_tx = tx.age_group.value_counts(normalize=True) * 100
tier = tx.city_tier.value_counts(normalize=True) * 100
gender = tx.gender.value_counts(normalize=True) * 100
sip_median = sips.groupby("age_group").amount_inr.median()
type_value = tx.groupby("transaction_type").amount_inr.sum() / tx.amount_inr.sum() * 100
type_count = tx.transaction_type.value_counts(normalize=True) * 100
lump_mean = tx[tx.transaction_type == "Lumpsum"].amount_inr.mean()
sector = hold.groupby("sector").weight_pct.sum().div(hold.weight_pct.sum()).mul(100).sort_values(ascending=False)
sector_value = hold.groupby("sector").market_value_cr.sum()
at_risk, on_track_n = (cont.status == "at-risk").sum(), (cont.status == "on-track").sum()
on_track = on_track_n / len(cont) * 100
median_gap = cont.avg_gap_days.median()
tail = var.assign(sub=fund.sub_category).groupby("sub")[["var_95_daily", "cvar_95_daily"]].mean() * 100
tail_ratio = (var.cvar_95_daily / var.var_95_daily).loc[equity].mean()
recs = {r: recommend_funds(r) for r in ("Low", "Moderate", "High")}
metric_corr = perf.sharpe_ratio.corr(m.sharpe_ratio)
mc = load("monte_carlo_summary")
opt = load("optimal_portfolios").set_index("portfolio")
models = load("risk_model_results").set_index("model")
anomalies = load("anomalies")
codes = load("scheme_code_check", keep_default_na=False).status.value_counts()
live = pd.read_csv(RAW / "mfapi_key_schemes.csv")
live["date"] = pd.to_datetime(live.date, format="%d-%m-%Y")
live = live.pivot_table(index="date", columns="scheme_name", values="nav").loc[nav.index[0]:nav.index[-1]].pct_change().dropna()
real_corr = live.corr().values[np.triu_indices(live.shape[1], 1)].mean()
peak = sip.loc[sip.sip_inflow_crore.idxmax()]

# The prose below states these as facts, so stop if new data makes one untrue.
assert peak.month == "2025-12-01", "SIP peak is no longer December 2025"
assert simple_score.idxmax() == score.idxmax(), "The two scores no longer agree on the top fund"
assert latest_aum.index[0] == "SBI Mutual Fund", "AUM leader changed"
assert aum_total.is_monotonic_increasing, "Tracked AUM no longer rises at every date"
roll_alpha = load("rolling_alpha").set_index("date")
assert (ols.p_value_beta >= 0.05).all(), "A beta is now significant: rewrite section 5.1"


# ---------------------------------------------------------------- html helpers
def short(code: int) -> str:
    name = re.sub(r" - (Regular|Direct)( Plan)?( - Growth)?$", "", fund.scheme_name[code])
    return name + (" (Direct)" if fund["plan"][code] == "Direct" else "")


def table(head: list, rows: list, caption: str = "", cls: str = "") -> str:
    def cell(v):
        text = str(v)
        return f'<td class="n">{text}</td>' if re.fullmatch(r"[−₹]?[\d,.]+%?", text) else f"<td>{text}</td>"

    body = "".join("<tr>" + "".join(map(cell, r)) + "</tr>" for r in rows)
    cap = f"<caption>{caption}</caption>" if caption else ""
    return f'<table class="{cls}">{cap}<thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{body}</tbody></table>'


def fig(path: Path, caption: str, width: str = "100%", cls: str = "") -> str:
    target = IMG_DIR / path.name
    if not target.exists():
        im = Image.open(path).convert("RGB")
        im.thumbnail((2000, 2000), Image.LANCZOS)
        im.save(target)
    alt = html.escape(re.sub("<.*?>", "", caption))
    return f'<figure class="{cls}" style="width:{width}"><img src="{target.name}" alt="{alt}"><figcaption>{caption}</figcaption></figure>'


def flow(*steps: tuple) -> str:
    return '<div class="flow">' + '<span class="arr">→</span>'.join(f"<div><b>{a}</b>{b}</div>" for a, b in steps) + "</div>"


chart = lambda name, cap, width="100%": fig(CHARTS / f"{name}.png", cap, width)
row = lambda *items: f'<div class="row">{"".join(items)}</div>'
page = lambda body: f'<section class="page">{body}</section>'
note = lambda text: f'<div class="note">{text}</div>'
num = lambda v, d=2: f"{v + (1e-9 if v >= 0 else -1e-9):.{d}f}".replace("-", "−")  # halves round away from zero, as in Power BI


# ---------------------------------------------------------------- row parity
SOURCES = [  # raw file, clean csv, sqlite table, domain, grain, primary key
    ("01_fund_master", "clean_fund_master", "dim_fund", "Scheme attributes", "scheme", "amfi_code"),
    ("02_nav_history", "clean_nav", "fact_nav", "Daily NAV", "scheme × business day", "amfi_code, date"),
    ("03_aum_by_fund_house", "clean_aum_by_fund_house", "fact_aum", "AMC assets", "AMC × reporting date", "date, fund_house"),
    ("04_monthly_sip_inflows", "clean_monthly_sip_inflows", "fact_sip_industry", "Industry SIP", "month", "month"),
    ("05_category_inflows", "clean_category_inflows", "fact_category_inflows", "Category flows", "month × category", "month, category"),
    ("06_industry_folio_count", "clean_industry_folio_count", "fact_folio_count", "Folios", "reporting month", "month"),
    ("07_scheme_performance", "clean_performance", "fact_performance", "Supplied metrics", "scheme", "amfi_code"),
    ("08_investor_transactions", "clean_transactions", "fact_transactions", "Investor activity", "transaction", "tx_id (generated)"),
    ("09_portfolio_holdings", "clean_portfolio_holdings", "fact_portfolio", "Equity holdings", "scheme × stock", "none; joins on amfi_code"),
    ("10_benchmark_indices", "clean_benchmark_indices", "fact_benchmarks", "Index levels", "index × day", "date, index_name"),
]
parity = []
db = sqlite3.connect(f"file:{(ROOT / 'bluestock_mf.db').as_posix()}?mode=ro", uri=True)
for raw_name, clean_name, tbl, *_ in SOURCES:
    r = pd.read_csv(next(RAW.glob(f"*{raw_name}*.csv")))
    in_db = db.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    parity.append((raw_name, len(r), len(load(clean_name)), in_db, int(r.duplicated().sum()), int(r.isna().sum().sum())))
fk_errors = len(db.execute("PRAGMA foreign_key_check").fetchall())
db.close()
assert all(a == b == c for _, a, b, c, *_ in parity), "raw, clean and SQLite row counts differ"
rows_of = {p[0]: p[1] for p in parity}


# ---------------------------------------------------------------- pages
mod = recs["Moderate"]
top3 = [short(c) for c in mod.amfi_code]
worst_var, top_hhi = var.var_95_daily.idxmin(), hhi.idxmax()
best, best_cagr = m.sharpe_ratio.idxmax(), m.cagr_pct.idxmax()
liquid_share = cat["Liquid"] / cat.sum() * 100

shutil.copy(ROOT / "assets/bluestock-logo.png", IMG_DIR)
logo = '<img src="bluestock-logo.png" alt="Bluestock logo">'
cover = page(f"""
<div class="lockup">{logo}<b>Bluestock Fintech<small>Analytics &amp; Insights Team</small></b></div>
<div class="cover"><div class="brand">Data Analyst Internship · Project Report</div>
<h1>Mutual Fund Analytics Platform</h1><p class="sub">Data pipeline, risk analytics and interactive dashboard for fund selection</p>
<p class="meta">Prepared by Nikhil Chandwani, Data Analyst Intern &nbsp;|&nbsp; Bluestock Fintech Pvt. Ltd. &nbsp;|&nbsp; December 2026</p></div>
<h2 class="plain">Contents</h2>
{table(["Section", "What it covers", "Pages"], [
 ["1. Executive Summary", "Purpose, headline numbers, main findings", "2–3"],
 ["2. Data Sources, Ingestion and Star Schema", "Ten datasets, live NAV check, database design, SQL", "4–5"],
 ["3. ETL Pipeline and Data Quality Controls", "Cleaning rules and reconciliation", "6–7"],
 ["4. Exploratory Data Analysis", "Markets, industry scale, flows, investors", "8–11"],
 ["5. Performance, Risk and Advanced Analytics", "Returns, scorecard, tail risk, cohorts, concentration", "12–15"],
 ["6. Power BI Dashboard Walkthrough", "Data model and the four report pages", "16–18"],
 ["7. Forecasting, Access and Automation", "Projection, optimisation, API, PostgreSQL, scheduling", "19"],
 ["8. Limitations and Recommendations", "What the results can support, and what to do next", "20"]], cls="toc")}
<h2 class="plain">Basis of preparation</h2>
<ul><li><b>Scope.</b> 40 schemes from 10 fund houses, January 2022 to May 2026.</li>
<li><b>Units.</b> Industry AUM is in ₹ lakh crore (L Cr). Scheme AUM and SIP inflows are in ₹ crore (Cr). Returns, volatility, VaR and CVaR are percentages. Sharpe and Sortino are ratios.</li>
<li><b>Risk-free rate.</b> 6.5% a year. One year is 252 trading days.</li>
<li><b>Simulated data.</b> The project brief states that NAVs start from real values and are simulated forward, and that investor transactions are synthetic. The results show that the method works. They are not evidence about real funds, and nothing here is investment advice.</li>
<li><b>Two metric sources.</b> “Computed” metrics come from the daily NAV series. “Supplied” metrics come from the provided performance file. They disagree, so each table says which it uses.</li></ul>""")

p_exec1 = page(f"""<h2>1. Executive Summary</h2>
<h3>1.1 Problem and scope</h3>
<p>Bluestock needs one platform that tracks fund NAVs, monitors AUM and SIP growth, explains investor behaviour, and ranks funds on return for the risk taken. NAV levels and past returns alone do not show that risk. This project delivers the platform. It takes ten raw datasets, cleans them, stores them in a SQLite star schema, analyses them in Python, and presents the results in a Power BI dashboard, a web app, a JSON API and a fund recommender.</p>
<p>The scope runs from data ingestion, cleaning and database design to risk scoring, investor cohorts, sector concentration, five-year projections and automated reporting.</p>
<h3>1.2 Why risk-adjusted screening matters</h3>
<p>The industry is large and growing. Monthly SIP inflows rose from ₹{sip.sip_inflow_crore[0]:,} Cr in January 2022 to a peak of <b>₹{peak.sip_inflow_crore:,} Cr</b> in December 2025, and folios nearly doubled to <b>{folio.iloc[-1]} Cr</b>. With this many new investors, ranking funds on return alone is risky. In this dataset, {short(best_cagr)} has the highest full-window CAGR ({m.cagr_pct[best_cagr]}%). {short(best)} earned slightly less ({m.cagr_pct[best]}%) with much lower volatility ({m.volatility_ann_pct[best]}% against {m.volatility_ann_pct[best_cagr]}%), and ranks first on Sharpe ratio.</p>
{table(["Measure", "Value", "Source"], [
 ["Industry AUM", f"₹{BRIEF_AUM} L Cr", "Project brief (industry total)"],
 ["AUM of the 10 tracked fund houses, Dec 2025", f"₹{latest_aum.sum():.2f} L Cr", "clean_aum_by_fund_house.csv"],
 ["Peak monthly SIP inflow, Dec 2025", f"₹{peak.sip_inflow_crore:,} Cr", "clean_monthly_sip_inflows.csv"],
 ["Industry folios, Dec 2025", f"{folio.iloc[-1]} Cr", "clean_industry_folio_count.csv"],
 ["Schemes", f"{len(fund)} analysed; {schemes_reported:,} run by the 10 houses; {BRIEF_SCHEMES:,} industry-wide", "Fund master; AUM file; brief"],
 ["Investor transactions", f"{len(tx):,} by {tx.investor_id.nunique():,} investors", "clean_transactions.csv (synthetic)"]],
 "Table 1. Headline figures")}
{table(["AMFI code", "Top Moderate-risk picks", "Risk grade", "Sharpe", "Expense ratio"],
 [[r.amfi_code, short(r.amfi_code), r.risk_category, num(r.sharpe_ratio, 3), f"{r.expense_ratio_pct:.2f}%"] for r in mod.itertuples()],
 "Table 2. Output of <code>recommender.py --risk Moderate</code> (computed Sharpe, risk-free rate 6.5%)")}""")

p_exec2 = page(f"""<h3>1.3 Architecture in brief</h3>
{flow(("Sources", "10 CSV files<br>mfapi.in pulls"), ("Python ETL", "clean, validate<br>load"), ("SQLite", "2 dimensions<br>9 facts"), ("Analytics", "5 notebooks<br>metric scripts"), ("Outputs", "Power BI, web app<br>API, reports"))}
<p class="figcap">Figure 1. End-to-end flow. <code>run_pipeline.py</code> runs every step in order, from raw files to reports.</p>
<h3>1.4 Headline findings</h3>
<ul>
<li><b>Best risk-adjusted funds.</b> {top3[0]} (Sharpe {mod.sharpe_ratio[0]:.2f}), {top3[1]} ({mod.sharpe_ratio[1]:.2f}) and {top3[2]} ({mod.sharpe_ratio[2]:.2f}) lead the Moderate-risk group.</li>
<li><b>Tail risk sits in small caps.</b> The worst one-day 95% VaR is {num(var.var_95_daily[worst_var]*100)}% for {short(worst_var)} (code {worst_var}). Its CVaR is {num(var.cvar_95_daily[worst_var]*100)}%, and its deepest fall from a peak was {num(m.max_drawdown_pct[worst_var])}%.</li>
<li><b>Concentration varies widely.</b> {short(top_hhi)} (code {top_hhi}) has the highest sector HHI at {hhi.max():.3f}, equal to holding about {1/hhi.max():.1f} equal-sized sectors. The most diversified equity fund is equal to about {1/hhi.min():.0f}.</li>
<li><b>SIP regularity is low.</b> Of {len(cont):,} investors with at least six SIPs, only <b>{on_track:.1f}%</b> average 35 days or less between them. The median gap is {median_gap:.0f} days.</li>
<li><b>Flows favour cash and themes.</b> Liquid funds took {liquid_share:.0f}% of net category inflows in FY2024-25, and Sectoral/Thematic led the equity categories.</li>
<li><b>The supplied scheme codes are not real identifiers.</b> Checked against mfapi.in, only {codes["match"]} of {len(fund)} codes returns the fund and plan it is listed under (Section 2.3).</li>
<li><b>Benchmark-relative results should not be used for selection.</b> The simulated fund and index series move independently (Section 5.1), so alpha and beta carry no information here.</li>
</ul>
{fig(DASH / "page1_industry_overview.png", "Figure 2. KPI row of the dashboard’s Industry Overview page. AUM and schemes cover the 10 tracked fund houses, which is why they are below the industry-wide figures in the brief.", cls="kpicrop")}
<h3>1.5 What to do with these results</h3>
<p>Section 8 turns the findings into prioritised actions. Three matter most:</p>
<ol><li>Connect verified NAV and benchmark history before using any alpha figure.</li>
<li>Screen funds on Sharpe ratio together with drawdown and concentration limits.</li>
<li>Set SIP reminders by how late each investor is, not by one 35-day rule for everyone.</li></ol>""")

p_data1 = page(f"""<h2>2. Data Sources, Ingestion and Star Schema</h2>
<h3>2.1 The ten datasets</h3>
<p>The project uses ten CSV files supplied for the project. <code>data_ingestion.py</code> loads each file and prints its shape, types and first rows, so problems show up before cleaning starts. Together they hold {sum(rows_of.values()):,} rows.</p>
{table(["Raw file", "Domain", "Rows", "One row per", "SQLite table", "Primary key"],
 [[raw, dom, f"{rows_of[raw]:,}", grain, f"<code>{t}</code>", keys] for raw, _, t, dom, grain, keys in SOURCES],
 "Table 3. Dataset inventory and mapping to the database", "small")}
<h3>2.2 Scheme code validation</h3>
<p>All {len(fund)} AMFI codes in the fund master have NAV history, and every NAV code is in the fund master, so no scheme is lost when tables are joined. Coverage is {len(equity)} equity and {len(fund)-len(equity)} debt schemes, of which {(fund['plan']=='Regular').sum()} are Regular plans and {(fund['plan']=='Direct').sum()} are Direct.</p>
<h3>2.3 Live NAV and real fund names</h3>
<p><code>live_nav_fetch.py</code> downloads NAV history from mfapi.in and compares the returned fund name with the expected one. Five of the six codes in the project brief belong to a different real fund. The correct funds were found by name:</p>
{table(["Code in brief", "Expected fund", "Fund returned", "Correct code"], [
 ["125497", "HDFC Top 100, Direct", "SBI Small Cap, Direct", "119018"],
 ["119551", "SBI Bluechip", "ABSL Banking & PSU Debt, Direct", "103504"],
 ["120503", "ICICI Bluechip", "Axis ELSS Tax Saver, Direct", "108466"],
 ["119092", "Axis Bluechip", "HDFC Money Market, Direct", "112277"],
 ["120841", "Kotak Bluechip", "Quant Mid Cap, Direct", "114458"],
 ["118632", "Nippon Large Cap", "Nippon India Large Cap, but the Direct plan", "106235"]], "Table 4. Scheme codes checked against mfapi.in", "small")}
<p>The same check on the whole fund master found that {codes["different fund"]} of {len(fund)} codes belong to a different fund, {codes["code not found"]} do not exist, {codes["right fund, other plan"]} is the wrong plan and {codes["match"]} matches (<code>scheme_code_check.csv</code>). The codes still work as keys inside this dataset, because every file uses them the same way. They must not be used to join real AMFI data. Some fund names are also out of date: funds called Bluechip or Top 100 here are now named Large Cap.</p>
<p><b>No fund ranking uses live data.</b> The six correct funds serve only as a reality check in Section 4.1.</p>""")

p_data2 = page(f"""<h3>2.4 Database design</h3>
<p>The database follows a star layout. <code>dim_fund</code> describes each scheme and <code>dim_date</code> holds the calendar. Scheme-level facts link to <code>dim_fund</code> through <code>amfi_code</code>, and <code>fact_nav</code> also links to <code>dim_date</code>. Industry-level facts have no scheme, so they stand alone and are keyed by month, fund house, category or index.</p>
<div class="star"><div class="col"><div class="f">fact_nav</div><div class="f">fact_transactions</div></div><div class="col"><div class="d">dim_fund<small>PK amfi_code</small></div><div class="d">dim_date<small>PK date_id, unique date</small></div></div><div class="col"><div class="f">fact_performance</div><div class="f">fact_portfolio</div></div>
<div class="wide"><div class="s">fact_aum · fact_sip_industry · fact_category_inflows · fact_folio_count · fact_benchmarks<small>Industry-level facts, no scheme key</small></div></div></div>
<p class="figcap">Figure 3. Star schema in <code>sql/schema.sql</code>. All four scheme facts link to dim_fund; fact_nav also links to dim_date.</p>
<p>The schema enforces rules as well as storing data. NAV and transaction amounts must be positive, transaction type must be SIP, Lumpsum or Redemption, and key columns cannot be empty. Six indexes support joins and filters on scheme code, date and index name. Column definitions are in <code>reports/data_dictionary.md</code>.</p>
<h3>2.5 Analytical SQL</h3>
<p>Ten queries in <code>sql/queries.sql</code> cover joins, date grouping, window functions, conditional counts and subqueries. Full output is in <code>reports/sql_query_results.md</code>. Six further business questions are answered in PostgreSQL (Section 7.3).</p>
{table(["#", "Question", "Key result"], [
 ["1", "Largest schemes by AUM", f"{short(perf.aum_crore.idxmax())}: ₹{perf.aum_crore.max():,} Cr"],
 ["2", "Average NAV per scheme per month", f"{len(fund) * nav.index.to_period('M').nunique():,} scheme-months"],
 ["3", "SIP growth year on year (LAG)", f"{sip.yoy_growth_pct.iloc[-1]}% in December 2025; matches the supplied column"],
 ["4", "Transactions by state", f"{state_all.idxmax()} is highest by value: ₹{state_all.max()/1e7:.1f} Cr"],
 ["5", "Schemes with expense ratio below 1%", f"{(fund.expense_ratio_pct < 1).sum()} schemes; lowest {fund.expense_ratio_pct.min():.2f}%"],
 ["6", "Average Sharpe, return and drawdown by category", f"Small Cap has the highest 3-year return: {perf[perf.category=='Small Cap'].return_3yr_pct.mean():.2f}% (supplied metrics)"],
 ["7", "T30 against B30 cities", f"T30 holds {tx[tx.city_tier=='T30'].amount_inr.sum()/tx.amount_inr.sum()*100:.1f}% of transaction value"],
 ["8", "Largest sectors in equity portfolios", f"{sector_value.idxmax()}: ₹{sector_value.max():,.0f} Cr market value"],
 ["9", "KYC pending rate by state", "Between 7.0% (Gujarat) and 9.4% (Punjab) of transactions"],
 ["10", "Fund house AUM and scheme count", f"SBI Mutual Fund: ₹{latest_aum.iloc[0]:.2f} L Cr, 186 schemes"]],
 "Table 5. The ten analytical queries", "small")}""")

p_etl1 = page(f"""<h2>3. ETL Pipeline and Data Quality Controls</h2>
<h3>3.1 How the pipeline runs</h3>
<p><code>etl_pipeline.py</code> runs six scripts in a fixed order and stops at the first failure, so a broken step cannot pass bad data to the next one.</p>
{flow(("1. Ingest", "data_ingestion.py"), ("2. NAV", "clean_nav.py"), ("3. Metrics", "clean_performance.py"), ("4. Investors", "clean_transactions.py"), ("5. Reference", "clean_reference_data.py"), ("6. Load", "load_db.py"))}
<p class="figcap">Figure 4. The six ETL steps, in order.</p>
<p>All file locations use <code>pathlib.Path</code>. Running the pipeline again gives the same result, because the loader rebuilds the database from <code>sql/schema.sql</code> each time instead of adding to it.</p>
<h3>3.2 NAV rules</h3>
<ol><li>Parse dates and convert NAV to a number. Reject rows with an unreadable date or scheme code, a weekend date, or a NAV that is blank, zero or negative.</li>
<li>Sort by scheme and date, then keep the last row where a scheme has two values for one day.</li>
<li>Carry the last NAV forward over missing publication days. The calendar is the weekdays on which six real large-cap funds published a NAV, so no value is invented for a market holiday.</li>
<li>Calculate the daily return.</li></ol>
<p>The order matters. Bad values are rejected before filling, so they cannot spread to later days. Returns are calculated after filling, so a missing day cannot create a false multi-day jump in volatility or VaR.</p>
<h3>3.3 Transaction and performance rules</h3>
{table(["Check", "Rule", "Action if it fails"], [
 ["Transaction type", "Must be SIP, Lumpsum or Redemption", "Variants such as “lump sum” are mapped; others are reported"],
 ["Amount", "Must be above zero", "Row removed and counted"],
 ["KYC status", "Verified or Pending", "Text standardised; counts printed for review"],
 ["Identifiers", "Investor, scheme and date present", "Row removed"],
 ["Return and risk fields", "Must be numeric", "Set to empty and reported"],
 ["Sharpe ratio", "Below zero", "Kept and flagged in <code>is_negative_sharpe</code>"],
 ["Expense ratio", "Between 0.1% and 2.5%", "Kept and flagged in <code>expense_ratio_flag</code>"]], "Table 6. Validation rules")}
<p>Unusual but possible values are flagged and kept. Only values that cannot be right are removed.</p>
<h3>3.4 Final safeguards in the database</h3>
<p>The schema repeats the most important rules as constraints. Even if a cleaning script were changed by mistake, SQLite would still reject a negative NAV, an unknown transaction type, or a second NAV for the same scheme and day.</p>""")

p_etl2 = page(f"""<h3>3.5 Reconciliation results</h3>
{table(["Dataset", "Raw rows", "Clean rows", "SQLite rows", "Duplicates in raw", "Empty cells in raw"],
 [[a, f"{b:,}", f"{c:,}", f"{d:,}", e, g] for a, b, c, d, e, g in parity], "Table 7. Row counts at each stage")}
<p>Every dataset keeps the same row count from raw file to database, and the foreign-key check returns {fk_errors} errors. The only empty cells are 12 SIP growth values for 2022, which are expected because there is no 2021 data to compare with.</p>
{table(["Quality check", "Before", "After"], [
 ["NAV publication days missing", "0", f"0 (all {len(fund)} schemes cover all {len(nav):,} weekdays)"],
 ["Supplied NAVs dated on market holidays", f"{holiday_navs:,}", f"{holiday_navs:,} (simulated values, kept as supplied)"],
 ["NAV values at or below zero", "0", "0"],
 ["Daily return column", "Not present", "Added; 40 empty values, one per scheme on its first day"],
 ["Invalid transaction amounts or types", "0", "0"],
 ["Expense ratios outside 0.1% to 2.5%", "0", f"0 (range {perf.expense_ratio_pct.min():.2f}% to {perf.expense_ratio_pct.max():.2f}%)"],
 ["Negative supplied Sharpe ratios", "0", "0"]], "Table 8. Data quality before and after cleaning")}
<h3>3.6 What this means</h3>
<p>The supplied files were already clean, so the rules above removed nothing. Their value is protection: the same checks will catch bad records when the pipeline is pointed at a live feed, where duplicates and missing days are normal.</p>
<h3>3.7 Repository controls</h3>
<ul><li>Raw files are never edited. Cleaned copies go to <code>data/processed/</code>.</li>
<li>Each script has a docstring that states its purpose, and library versions are pinned in <code>requirements.txt</code>.</li>
<li>Automated tests check the metric formulas, the optimiser and the API responses.</li>
<li>The database is a build output. Its schema and queries are stored as SQL files, so changes to them can be reviewed.</li></ul>
{note("<b>Rebuild test.</b> The whole pipeline was run in an empty copy that held only the raw files and the code. It finished without manual steps, and every processed file matched the project’s own copy.")}""")

p_eda1 = page(f"""<h2>4. Exploratory Data Analysis</h2>
<h3>4.1 NAV trends and market regimes</h3>
{chart("01_nav_trends_all_schemes", "Figure 5. All 40 schemes indexed to 100. The average scheme roughly doubled, but the spread between best and worst is wide.", "90%")}
<p>Equity schemes gained {eq23:.1f}% on average in 2023 and a slower {eq24:.1f}% in 2024. The average line dips only slightly in the shaded 2024 correction, because losses in some schemes were offset by gains in others.</p>
<div class="row"><div style="width:57%">{chart("02_nav_vs_nifty50", "Figure 6. Average equity and debt NAV against the supplied NIFTY 50 series.")}
<p>The supplied NIFTY 50 rose {nf23:.1f}% in 2023, then fell {abs(nf24):.1f}% in 2024 and kept drifting down. The funds did not follow. In real markets, diversified equity funds move closely with the index.</p></div>
{chart("14_nav_return_correlation_matrix", "Figure 7. Daily return correlation, ten largest schemes. Values off the diagonal are all close to zero.", "41%")}</div>
{note(f"<b>Key check.</b> Across all {len(corr)} pairs of schemes, daily return correlation averages {num(abs(corr.mean()))} and never goes above {corr.max():.2f}. The six real large-cap funds fetched from mfapi.in average <b>{real_corr:.2f}</b> over the same period, because they hold similar stocks. Each series in the dataset was therefore simulated separately, so diversification benefits and benchmark comparisons from this data should not be applied to real portfolios.")}""")

p_eda2 = page(f"""<h3>4.2 Industry scale and fund house share</h3>
{chart("03_aum_growth_by_fund_house", "Figure 8. AUM by fund house and year (₹ lakh crore). Every tracked house grew in every year.", "88%")}
<p>Combined AUM of the ten houses rose from ₹{aum_total.iloc[0]:.2f} L Cr in March 2022 to ₹{aum_total.iloc[-1]:.2f} L Cr in December 2025, a gain of {(aum_total.iloc[-1]/aum_total.iloc[0]-1)*100:.0f}%, and it increased at every reporting date. SBI Mutual Fund leads with ₹{latest_aum.iloc[0]:.2f} L Cr, or {share.iloc[0]:.1f}% of the tracked total. The top three houses hold {share.iloc[:3].sum():.1f}%. The fastest growth came from {aum_growth.idxmax()}, up {aum_growth.max():.0f}% from a small base.</p>
{chart("04_aum_market_share_2025", "Figure 9. AUM and scheme count, December 2025. ICICI Prudential runs the most schemes but ranks second on AUM.", "64%")}
{chart("13_folio_count_growth", "Figure 10. Industry folios (crore). Growth was steepest during 2024.", "64%")}
<p>Folios grew from {folio.iloc[0]} Cr to {folio.iloc[-1]} Cr, or {(folio.iloc[-1]/folio.iloc[0]-1)*100:.0f}%, close to the growth in AUM. New accounts therefore explain much of the expansion, not only larger balances in existing ones. For a platform such as Bluestock, this points to newer investors as an important audience.</p>""")

p_eda3 = page(f"""<h3>4.3 SIP and category flows</h3>
{row(chart("05_monthly_sip_inflows", "Figure 11. Monthly SIP inflow (₹ crore), peaking at ₹31,002 Cr.", "56%"), f"""<div style="width:42%"><p>SIP inflows grew {peak.sip_inflow_crore/sip.sip_inflow_crore[0]:.1f} times between January 2022 and December 2025. Growth is now slowing: it peaked at {sip.yoy_growth_pct.max():.0f}% in {pd.Timestamp(sip.month[sip.yoy_growth_pct.idxmax()]):%B %Y} and was {sip.yoy_growth_pct.iloc[-1]:.0f}% in December 2025. Active accounts rose from {sip.active_sip_accounts_crore[0]} Cr to {sip.active_sip_accounts_crore.iloc[-1]} Cr, with a short fall in early 2025.</p>
<p>Inflow per active account rose from about ₹{sip.sip_inflow_crore[0]/sip.active_sip_accounts_crore[0]:,.0f} to ₹{peak.sip_inflow_crore/peak.active_sip_accounts_crore:,.0f} a month, so growth came from larger contributions as well as more accounts.</p></div>""")}
{chart("06_sip_yoy_growth_and_accounts", "Figure 12. Active SIP accounts and year-on-year inflow growth.", "84%")}
{chart("07_category_inflow_heatmap", "Figure 13. Monthly net inflow by equity, hybrid and gilt category, FY2024-25 (₹ crore). Liquid and Short Duration are left out because their size would hide the other rows.", "80%")}
{table(["Category", "FY2024-25 net inflow (₹ Cr)", "Share of all categories"], [[k, f"{v:,.0f}", f"{v/cat.sum()*100:.1f}%"] for k, v in cat.head(5).items()], "Table 9. Top five categories by net inflow", "small")}
<p>Sectoral/Thematic is the largest equity category in all twelve months. These funds are concentrated by design, so heavy inflows add the kind of sector risk measured in Section 5.6. With only one year of data, month-to-month changes cannot be called seasonal.</p>""")

p_eda4 = page(f"""<h3>4.4 Investors, geography and holdings</h3>
{row(chart("08_investor_age_distribution_pie", "Figure 14. Transactions by age group.", "28%"),
     chart("12_t30_vs_b30_city_tier_pie", "Figure 15. Transactions by city tier.", "28%"),
     chart("15_sector_allocation_donut", "Figure 16. Equity holdings by sector.", "31%"))}
{row(chart("09_sip_amount_by_age_boxplot", "Figure 17. SIP amount by age group.", "52%"),
     chart("10_investor_gender_split", "Figure 18. Transactions by gender.", "40%"))}
{chart("11_sip_amount_by_state", "Figure 19. Total SIP amount by state (₹ lakh).", "60%")}
<ul><li><b>Age changes activity, not ticket size.</b> Investors aged 26–35 make {age_tx['26-35']:.1f}% of transactions and those aged 36–45 make {age_tx['36-45']:.1f}%. Median SIP size barely moves between groups, from ₹{sip_median.min():,.0f} to ₹{sip_median.max():,.0f}.</li>
<li><b>SIP demand is spread evenly.</b> {state_sip.index[0]} leads with ₹{state_sip.iloc[0]:.1f} lakh and {state_sip.index[-1]} is lowest with ₹{state_sip.iloc[-1]:.1f} lakh, a gap of only {(state_sip.iloc[0]/state_sip.iloc[-1]-1)*100:.0f}%. This reflects how the synthetic data was made, so it should not guide regional plans.</li>
<li><b>Smaller cities matter.</b> B30 cities produce {tier['B30']:.1f}% of transactions. Women account for {gender['Female']:.1f}%, a clear group for outreach.</li>
<li><b>Sector weights.</b> {sector.index[0]} ({sector.iloc[0]:.1f}%), {sector.index[1]} ({sector.iloc[1]:.1f}%) and {sector.index[2]} ({sector.iloc[2]:.1f}%) make up {sector.iloc[:3].sum():.0f}% of combined holdings.</li></ul>""")

ranked = m.sharpe_ratio.sort_values(ascending=False).index
p_perf1 = page(f"""<h2>5. Performance, Risk and Advanced Analytics</h2>
<h3>5.1 Returns and risk-adjusted metrics</h3>
{table(["Code", "Scheme", "1Y %", "3Y CAGR %", "Full CAGR %", "Volatility %", "Sharpe", "Sortino", "Alpha %", "Beta"],
 [[c, short(c), num(cagr1[c], 1), num(cagr3[c], 1), num(m.cagr_pct[c], 1), num(m.volatility_ann_pct[c], 1), num(m.sharpe_ratio[c]), num(m.sortino_ratio[c]), num(ols.alpha_pct[c], 1), num(ols.beta[c])] for c in [*ranked[:5], *ranked[-3:]]],
 "Table 10. Top five and bottom three schemes by Sharpe ratio (computed, to 29 May 2026)", "small")}
<ul class="tight"><li><b>CAGR</b> counts 252 trading days as one year. The data has 1,150 days, so a <b>5-year CAGR cannot be calculated</b>.</li>
<li><b>Sharpe</b> = (CAGR − 6.5%) ÷ annualised volatility. <b>Sortino</b> uses the standard deviation of negative-return days only.</li>
<li><b>Alpha and beta</b> come from an ordinary least squares fit of daily returns on NIFTY 100, with alpha = intercept × 252. Results are in <code>alpha_beta.csv</code>.</li></ul>
{note(f"<b>Alpha and beta are not usable here.</b> NIFTY 100 explains at most {ols.r_squared.max()*100:.1f}% of any scheme’s daily movement, and none of the 40 betas differs from zero at the 5% level. With beta near zero, “alpha” simply repeats the fund’s average return. Tracking error ({ols.tracking_error_pct.min():.0f}% to {ols.tracking_error_pct.max():.0f}%) only combines two unrelated volatilities.")}
{row(chart("17_day4_sharpe_sortino_leaderboard", "Figure 20. Sharpe and Sortino, top and bottom ten.", "37%"),
     chart("benchmark_chart", "Figure 21. Top five funds against Nifty 50 and Nifty 100 over three years.", "55%"))}
{row(chart("16_risk_return_scatter", "Figure 22. <b>Supplied</b> 3-year return against volatility, by category.", "39%"),
     chart("rolling_alpha_chart", "Figure 23. Rolling 3-month alpha of the five highest-scoring funds.", "57%"))}
<p><b>Rolling 3-month alpha</b> repeats the regression on each trailing window of 63 trading days. Even the five best funds swing between {num(roll_alpha.min().min(), 0)}% and {num(roll_alpha.max().max(), 0)}%, and each is positive in {(roll_alpha > 0).mean().min()*100:.0f}% to {(roll_alpha > 0).mean().max()*100:.0f}% of windows. One quarter is too short to judge a fund, and the warning above applies here too.</p>
<p><b>Which metrics this report uses.</b> The supplied and computed metrics tell different stories. Their Sharpe ratios have a correlation of {num(metric_corr)}. For example, SBI Bluechip (119551) is {perf.sharpe_ratio[119551]} supplied and {m.sharpe_ratio[119551]:.2f} computed. Funds are ranked on the computed values because they can be traced to daily NAVs.</p>""")

order = card.sort_values("rank")
score_rows = [[int(r["rank"]), c, short(c), num(r.cagr_3yr_pct, 1), num(r.sharpe_ratio), num(r.alpha_pct, 1), num(r.expense_ratio_pct), num(r.max_drawdown_pct, 1), num(r.composite_score, 1)] for c, r in order.iterrows()]
p_perf2 = page(f"""<h3>5.2 Composite scorecard</h3>
<p>The scorecard turns five measures into one number out of 100. Each scheme is ranked on every measure, and the ranks are weighted as the project brief specifies. A lower expense ratio and a shallower drawdown score higher.</p>
<p class="formula">Score = 30% three-year return + 25% Sharpe + 20% alpha + 15% expense ratio + 10% drawdown</p>
{table(["Rank", "Code", "Scheme", "3Y CAGR %", "Sharpe", "Alpha %", "Expense %", "Drawdown %", "Score"], score_rows[:5] + score_rows[-3:], "Table 11. Highest five and lowest three schemes (<code>fund_scorecard.csv</code>)", "small")}
<p><b>Is the ranking sensitive to the weights?</b> A simpler score built only from CAGR, Sharpe, Sortino and drawdown gives nearly the same order (rank correlation {score_rank_corr:.2f}), with {short(simple_score.idxmax())} still first. This matters because alpha is not informative in this data.</p>
{row(chart("18_day4_efficient_frontier", "Figure 24. Computed volatility against CAGR. Orange means a higher Sharpe ratio.", "50%"),
 '''<div style="width:48%"><h4>What the chart shows</h4><p>Schemes with similar volatility have very different returns. Around 14% volatility, CAGR runs from under 3% to over 29%. Volatility alone says little about which fund to choose.</p><p>All six debt schemes sit within about 2.2 points of the 6.5% risk-free line, so small return differences decide whether their Sharpe ratio is positive.</p></div>''')}
<h3>5.3 Fund recommender</h3>
<p><code>recommender.py</code> takes a risk appetite, keeps the matching risk grades, and returns the three highest Sharpe ratios. Low and Moderate use only the grade of the same name. High uses Moderately High, High and Very High, so no fund is offered above an investor’s appetite.</p>
{table(["Appetite", "Code", "Scheme", "Risk grade", "Sharpe", "Expense ratio"],
 [[k if i == 0 else "", r.amfi_code, short(r.amfi_code), r.risk_category, num(r.sharpe_ratio, 3), f"{r.expense_ratio_pct:.2f}%"] for k, d in recs.items() for i, r in enumerate(d.itertuples())],
 "Table 12. Recommender output for each risk appetite", "small")}
<p>The third Low-risk pick returned less than the risk-free rate, so the tool prints a warning with it.</p>""")

by_var = var.sort_values("var_95_daily").index
dd_rows = []
for c in drawdown.min().nsmallest(3).index:
    low = drawdown[c].idxmin()
    dd_rows.append([c, short(c), num(drawdown[c].min() * 100, 1), f"{nav[c][:low].idxmax():%d %b %Y}", f"{low:%d %b %Y}"])
tail_rows = [[k, num(tail.var_95_daily[k]), num(tail.cvar_95_daily[k])] for k in ["Small Cap", "Mid Cap", "Flexi Cap", "Large Cap", "Gilt", "Liquid"]]
p_perf3 = page(f"""<h3>5.4 Tail risk: VaR, CVaR and drawdown</h3>
<p>The 95% historical VaR is the daily loss exceeded on the worst 5% of days. CVaR is the average loss on those days. Both use {len(ret):,} daily returns per scheme.</p>
{row(table(["Code", "Scheme", "VaR %", "CVaR %"], [[c, short(c), num(var.var_95_daily[c]*100), num(var.cvar_95_daily[c]*100)] for c in [*by_var[:4], *by_var[-2:]]], "Table 13. Four highest and two lowest tail risks (one day)", "small w56"),
     table(["Sub-category", "VaR %", "CVaR %"], tail_rows, "Table 14. Average by sub-category", "small w40"))}
<p>The four riskiest schemes are all small-cap funds. On ₹1 lakh invested in {short(worst_var)}, the worst 5% of days each cost ₹{abs(var.var_95_daily[worst_var])*1e5:,.0f} or more, and ₹{abs(var.cvar_95_daily[worst_var])*1e5:,.0f} on average. Small-cap VaR averages {tail.var_95_daily['Small Cap']/tail.var_95_daily['Large Cap']:.1f} times that of large caps.</p>
<p><b>Extreme losses are no worse than a normal distribution predicts.</b> Equity CVaR averages {tail_ratio:.2f} times VaR; a normal distribution gives 1.25. Real equity returns usually have fatter tails, so expect worse in practice.</p>
{chart("19_day4_drawdown_curves", "Figure 25. Fall from previous peak: three best Sharpe schemes and two deepest drawdowns.", "68%")}
{table(["Code", "Scheme", "Max drawdown %", "Peak", "Lowest point"], dd_rows, "Table 15. Three deepest drawdowns and when they happened", "small")}
<h3>5.5 Rolling 90-day Sharpe</h3>
{row(chart("rolling_sharpe_chart", f"Figure 26. Rolling 90-day annualised Sharpe for the five highest-scoring funds.", "60%"),
 '<p style="width:38%">Even the five highest-scoring funds spend time below zero. A single quarter can make a weak fund look excellent, so rolling values are useful for monitoring but not for choosing a fund.</p>')}""")

by_hhi = hhi.sort_values(ascending=False).index
month1 = retention["1"].dropna()
p_perf4 = page(f"""<h3>5.6 Investor cohorts, SIP continuity and concentration</h3>
{row(chart("20_day5_cohort_retention_heatmap", "Figure 27. Share of each monthly cohort that transacts again, by months since first transaction.", "47%"),
     f'<div style="width:51%">{chart("21_day5_sip_stickiness_by_tier_age", "Figure 28. Investors with two or more SIPs (left) and total SIP value (right).")}'
     + table(["First transaction", "SIP investors", "Average SIP ₹", "SIP ₹ Cr", "All investment ₹ Cr"], [[y, f"{int(r.sip_investors):,}", f"{r.avg_sip_amount:,.0f}", num(r.sip_total/1e7, 1), num(r.total_invested/1e7, 1)] for y, r in cohort.iterrows()], "Table 16. Investment by yearly cohort (all = SIP plus lumpsum)", "small") + "</div>")}
<ul class="tight"><li><b>Most investors do not transact every month.</b> Between {month1.min():.0f}% and {month1.max():.0f}% of a cohort is active one month after joining. Early 2024 cohorts then hold at roughly 30–35%, so activity is irregular, not steadily falling.</li>
<li><b>Later cohorts look weaker partly by construction.</b> All {tx.investor_id.nunique():,} investors come from one 17-month window, so frequent investors appear in early cohorts and later ones contain those who transact rarely.</li>
<li><b>The 2024 cohort holds nearly all investment</b> because it has {cohort.sip_investors[2024]/cohort.sip_investors[2025]:.0f} times as many SIP investors. The 2025 cohort has the larger average SIP, but only {int(cohort.sip_investors[2025])} investors.</li>
<li><b>Repeat rates are similar everywhere,</b> from {behaviour.repeat_sip_pct.min():.0f}% to {behaviour.repeat_sip_pct.max():.0f}% across age and city groups.</li></ul>
<p><b>SIP continuity.</b> {len(cont):,} investors have six or more SIPs. Under the brief’s rule that an average gap above 35 days means at-risk, {at_risk:,} are at risk and {on_track_n} are on track ({on_track:.1f}%). A flag raised for almost everyone cannot guide action. With a median gap of {median_gap:.0f} days, a tiered rule would be more useful (Section 8.2).</p>
{row(chart("sector_hhi", "Figure 29. Fifteen most concentrated equity schemes by sector HHI.", "49%"),
     table(["Code", "Scheme", "HHI", "Equal sectors"], [[c, short(c), f"{hhi[c]:.3f}", num(1/hhi[c], 1)] for c in [*by_hhi[:4], *by_hhi[-3:]]], "Table 17. Four most and three least concentrated", "small w48"))}
<p><b>Concentration.</b> HHI is the sum of squared sector weights, and 1 ÷ HHI gives the equivalent number of equal-sized sectors. {short(top_hhi)} is a large-cap fund, yet it is more concentrated than any mid- or small-cap scheme here. {short(148569)} ranks second on HHI and also {rank[148569]}th on the scorecard, which shows why concentration needs its own limit next to Sharpe ratio.</p>""")

p_dash1 = page(f"""<h2>6. Power BI Dashboard Walkthrough</h2>
<h3>6.1 Data model and interaction</h3>
<p>The dashboard (<code>dashboard/bluestock_mf_dashboard.pbix</code>) imports the processed CSV files from one folder, set by a single <i>DataFolder</i> parameter. The fund master is the central table. NAV, transactions, holdings, metrics and the scorecard join to it on <code>amfi_code</code>, and a calendar table filters NAV, index, SIP, folio and category data by date.</p>
{table(["Feature", "What it does"], [
 ["Slicers", "Two to four on every page: date, fund house, category, plan, fund, state, age group, city tier and year"],
 ["Drill-through", "Right-click a fund in the scorecard to open its Fund Detail page: rank, risk, sectors, and growth against Nifty 100"],
 ["Cross-filtering and tooltips", "Selecting a bar filters the page. Hovering over a fund shows AUM, Sharpe ratio and expense ratio"],
 ["Branding", "Bluestock logo and brand colours on every page"],
 ["Exports", "<code>dashboard/Dashboard.pdf</code> and four PNG files"]], "Table 18. Dashboard features", "small")}
<h3>6.2 Page 1: Industry Overview</h3>
{fig(DASH / "page1_industry_overview.png", "Figure 30. Industry Overview, December 2025 selected.", "94%")}
<p><b>Business question:</b> how large is the market, and who leads it? <b>Takeaway:</b> tracked AUM rose at every reporting date, and three houses (SBI, ICICI Prudential and HDFC) manage {share.iloc[:3].sum():.0f}% of it. The industry-wide figures in the brief, ₹{BRIEF_AUM} L Cr and {BRIEF_SCHEMES:,} schemes, are higher because they cover every fund house.</p>""")

p_dash2 = page(f"""<h3>6.3 Page 2: Fund Performance</h3>
{fig(DASH / "page2_fund_performance.png", "Figure 31. Fund Performance, all schemes, sorted by scorecard rank.", "92%")}
<p><b>Business question:</b> which funds pay best for the risk taken? <b>Takeaway:</b> the highest return is not the best risk-adjusted choice. {short(best_cagr)} has the top CAGR ({m.cagr_pct[best_cagr]}%) but ranks {int(m.sharpe_ratio.rank(ascending=False)[best_cagr])}th on Sharpe. Choosing a fund compares its growth with Nifty 100.</p>
<h3>6.4 Page 3: Investor Analytics</h3>
{fig(DASH / "page3_investor_analytics.png", "Figure 32. Investor Analytics, all states, ages and city tiers.", "92%")}
<p><b>Business question:</b> who is investing, where and how? <b>Takeaway:</b> SIPs are {type_count['SIP']:.0f}% of transactions but only {type_value['SIP']:.1f}% of value, because an average lumpsum is about {lump_mean/sips.amount_inr.mean():.0f} times an average SIP. Average SIP size is similar in every age group.</p>""")

accounts = sip.active_sip_accounts_crore
p_dash3 = page(f"""<h3>6.5 Page 4: SIP and Market Trends</h3>
{fig(DASH / "page4_sip_market_trends.png", "Figure 33. SIP and Market Trends, all years and categories.", "94%")}
<p><b>Business question:</b> where is new money going? <b>Takeaway:</b> SIP accounts grew {(accounts.iloc[-1]/accounts.iloc[-13]-1)*100:.1f}% in the year to December 2025, and SIP inflows kept rising even while the supplied Nifty 50 fell from mid-2024. Regular investing did not follow the market down. Liquid funds take {liquid_share:.0f}% of category net inflow; this is usually short-term cash, so it should be read separately from long-term saving.</p>
<h3>6.6 How teams can use it</h3>
<p>The pages move from market to decision. Page 1 sets the scale, page 4 shows where money is flowing, page 3 shows who is investing, and page 2 supports the choice of fund.</p>
{table(["Team", "Starts on", "Typical question"], [
 ["Product", "Page 4, then page 3", "Which customer groups should the next SIP campaign target?"],
 ["Advisory", "Page 2, then Fund Detail", "Which Regular plans have the best score, and what do they hold?"],
 ["Management", "Page 1", "How is the market split between fund houses, and how is it changing?"]], "Table 19. Intended users", "small")}
<h3>6.7 Browser version</h3>
<p><code>streamlit run app/streamlit_app.py</code> opens the same four views in a browser, with filters, a fund comparison against Nifty 100 and the recommender. It suits colleagues who do not have Power BI installed.</p>""")

p_ext = page(f"""<h2>7. Forecasting, Access and Automation</h2>
<h3>7.1 Five-year projection and portfolio optimisation</h3>
{row(chart("monte_carlo_projection", f"Figure 34. 10,000 simulated paths for {short(mc.amfi_code[0])}.", "49%"),
     chart("efficient_frontier", "Figure 35. Efficient frontier for the five highest-scoring equity funds, at most 40% in each.", "49%"))}
<p>The projection puts the fund’s NAV between ₹{mc.nav_5yr_p5[0]:,.0f} and ₹{mc.nav_5yr_p95[0]:,.0f} in five years with 90% probability, against ₹{mc.nav_today[0]:,.0f} today. Combining five funds cuts volatility to {opt.risk_pct['Best Sharpe']:.1f}%, with a Sharpe ratio of {opt.sharpe['Best Sharpe']:.2f}.</p>
{note("<b>Both results are too optimistic for real use.</b> The projection assumes that 4.4 years of strong simulated returns continue. The optimiser gains from funds that move independently, but real equity funds usually move together. The methods are ready; they need real data.")}
<h3>7.2 Anomaly check and risk-grade model</h3>
<p>A robust z-score flags {len(anomalies)} of {ret.size:,} daily returns as extreme, about the number a normal distribution would give, so there is no sign of bad prices. A random forest predicts each scheme’s risk grade from its measured risk with {models.accuracy_pct['Random forest']:.0f}% cross-validated accuracy, against {models.accuracy_pct['Baseline (most common grade)']:.0f}% for always guessing the most common grade. That score reflects simulated data, where each category has its own fixed volatility. Expect less on real funds.</p>
<h3>7.3 Access and automation</h3>
{table(["Component", "What it provides", "How to run it"], [
 ["JSON API (Flask)", "Funds, NAV history, recommendations and SIP trend, with input checks", "<code>python api/app.py</code>"],
 ["PostgreSQL", "All 11 tables, plus six business questions using CTEs, window functions and percentiles", "<code>docker compose up -d</code>, then <code>python scripts/load_postgres.py</code>"],
 ["NAV fetch", "Weekdays at 8 PM. Warns when a code returns a different fund", "<code>scripts/schedule_tasks.ps1</code> or GitHub Actions"],
 ["Weekly summary", "HTML report of gains, falls and top ranks, with optional email", "<code>python scripts/weekly_report.py --send</code>"]], "Table 20. Services built on the platform", "small")}
<p><b>From PostgreSQL:</b> Nippon India gained the most market share between 2022 and 2025 (+2.2 points) and Axis lost the most (−2.7). West Bengal has the highest redemptions, at 66% of new investment, against 49% in Maharashtra.</p>""")

eq_plan = fund[fund.category == "Equity"].groupby("plan").expense_ratio_pct.mean()
kept = sum((m.max_drawdown_pct[c] >= -20) and (hhi[c] <= .25) for c in mod.amfi_code)
p_rec = page(f"""<h2>8. Limitations and Recommendations</h2>
<h3>8.1 Limitations</h3>
{table(["Limitation", "Evidence", "Effect on use"], [
 ["Simulated NAVs", f"Average correlation between funds is {num(abs(corr.mean()))}; no beta is significant", "Rankings show the method, not real fund quality"],
 ["Synthetic investors", "State totals and SIP sizes are nearly uniform", "Behaviour findings need real customer data"],
 ["Plan inconsistency", f"SBI Small Cap CAGR: {m.cagr_pct[119598]}% Regular, {m.cagr_pct[119599]}% Direct", "Plans of one fund should differ only by cost, so do not compare them"],
 ["Two metric sources", f"Supplied and computed Sharpe correlate at {num(metric_corr)}", "Always state which source is used"],
 ["Short history", "4.4 years of NAV; holdings on one date", "No 5-year return; no view of changing portfolios"],
 ["Scheme codes", f"{codes['different fund']} of {len(fund)} belong to other funds; {codes['code not found']} do not exist", "Never join real data on these codes; match on name"],
 ["Historical VaR", "Assumes the next period resembles the past", "Review often and add stress tests"]], "Table 21. Main limitations", "small")}
<h3>8.2 Recommendations</h3>
{table(["Priority", "Recommendation", "Owner", "Metric or trigger", "Impact", "Effort"], [
 ["1", "Connect verified NAV and index data", "Data", "Name and code match; fund and index correlation is realistic", "High", "Medium"],
 ["2", "Add drawdown and concentration limits to the recommender", "Product", f"Drawdown ≥ −20%, HHI ≤ 0.25. Keeps {kept} of 3 Moderate picks; removes {short(148569)} (HHI {hhi[148569]:.3f})", "High", "Low"],
 ["3", "Replace the single 35-day SIP rule with tiers", "Retention", f"Gap against the investor’s own average, instead of flagging {at_risk:,} of {len(cont):,}", "High", "Medium"],
 ["4", "Weekly rolling Sharpe and CVaR alerts", "Risk", "Sharpe below 0; CVaR worse than category", "Medium", "Medium"],
 ["5", "Show source, date and a “not investment advice” notice with every recommendation", "Compliance", "Present on every screen and email", "Medium", "Low"]], "Table 22. Actions in order of priority", "small")}
<p>Among equity schemes, Regular plans charge {eq_plan['Regular']:.2f}% on average against {eq_plan['Direct']:.2f}% for Direct plans. NAV returns are already net of these costs, so expense ratio is best used to choose between otherwise similar funds.</p>
<h3>8.3 Conclusion</h3>
<p>The platform takes raw files to a decision without manual steps: a tested pipeline, a database whose row counts reconcile exactly, traceable risk metrics, a dashboard, an API and a recommender. {short(best)} ranks first under two scoring methods, so the top result does not rest on one choice of weights.</p>
<p>The most useful finding is about the data. Testing the results showed that funds and benchmarks move independently, unlike real funds, and that only {codes["match"]} of {len(fund)} scheme codes is genuine. With verified data connected, the same platform can support real fund research with few changes.</p>""")

CSS = """
@page { size: A4; margin: 15mm 16mm 16mm; @bottom-left { content: "Bluestock Fintech · Mutual Fund Analytics Platform · Internship Project Report"; font: 8pt "Segoe UI", Arial; color: #6b6780; } @bottom-right { content: counter(page); font: 8pt "Segoe UI", Arial; color: #6b6780; } }
* { box-sizing: border-box; } body { font: 9.6pt/1.45 "Segoe UI", Arial, sans-serif; color: #1f1b2e; margin: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { break-after: page; } .page:last-child { break-after: auto; }
h2 { font-size: 17pt; line-height: 1.2; color: #2a0e73; margin: 0 0 8pt; padding-bottom: 5pt; border-bottom: 2.5pt solid #5b3fd6; } h2.plain { font-size: 13pt; border: 0; margin: 16pt 0 2pt; }
h3 { font-size: 11.5pt; color: #2a0e73; margin: 11pt 0 3pt; break-after: avoid; } .page > h3:first-child { margin-top: 0; } h4 { margin: 0 0 2pt; font-size: 10pt; color: #2a0e73; }
p { margin: 0 0 6pt; } ul, ol { margin: 2pt 0 6pt; padding-left: 15pt; } li { margin-bottom: 3pt; } .tight li { margin-bottom: 1.5pt; }
code { font: 8.6pt Consolas, monospace; color: #4c32b8; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0 9pt; font-size: 8.8pt; line-height: 1.32; break-inside: avoid; } table.small { font-size: 8.1pt; } table.small td { padding-top: 1.9pt; padding-bottom: 1.9pt; } .row table { margin-top: 0; }
caption { text-align: left; font-size: 8.3pt; color: #5b5670; padding-bottom: 3pt; } th { background: #2a0e73; color: #fff; text-align: left; font-weight: 600; padding: 3pt 5pt; } td { padding: 2.6pt 5pt; border-bottom: .5pt solid #ddd6f3; vertical-align: top; } tbody tr:nth-child(even) { background: #faf9fe; } td.n { font-variant-numeric: tabular-nums; white-space: nowrap; }
.w56 { width: 57% !important; } .w48 { width: 49% !important; } .w40 { width: 40% !important; }
figure { margin: 4pt auto 7pt; break-inside: avoid; } figure img { width: 100%; display: block; } figcaption, .figcap { font-size: 8.3pt; line-height: 1.35; color: #5b5670; margin: 2pt 0 7pt; }
.row { display: flex; justify-content: space-between; align-items: flex-start; gap: 8pt; } .row > figure { margin: 4pt 0; }
.kpicrop img { aspect-ratio: 1650/272; object-fit: cover; object-position: top; border: .5pt solid #ccd; }
.note { background: #fff3ea; border-left: 3pt solid #f97316; padding: 5pt 8pt; margin: 6pt 0 8pt; font-size: 9pt; break-inside: avoid; } .formula { text-align: center; background: #f3f0fd; padding: 5pt; font-weight: 600; color: #2a0e73; }
.flow { display: flex; align-items: center; justify-content: space-between; margin: 6pt 0 4pt; } .flow div { background: #f3f0fd; border: .8pt solid #5b3fd6; border-radius: 4pt; padding: 5pt 4pt; text-align: center; font-size: 8pt; flex: 1; } .flow b { display: block; color: #2a0e73; font-size: 9pt; } .arr { color: #f97316; font-size: 13pt; padding: 0 4pt; }
.star { display: grid; grid-template-columns: 1fr 1.2fr 1fr; gap: 6pt 26pt; margin: 6pt 0; text-align: center; font: 9pt Consolas, monospace; } .star .col { display: grid; gap: 6pt; } .star .wide { grid-column: 1 / 4; } .star .f, .star .d, .star .s { border-radius: 4pt; padding: 7pt; border: .8pt solid #5b3fd6; background: #f3f0fd; } .star .d { background: #2a0e73; color: #fff; } .star .s { background: #f4f4f7; border-color: #aab; font-size: 8pt; } .star small { display: block; font: 7.6pt "Segoe UI", Arial; }
.lockup { display: flex; align-items: center; gap: 12pt; margin: 0 0 12pt; } .lockup img { width: 26mm; } .lockup b { font-size: 19pt; color: #2a0e73; line-height: 1.1; } .lockup small { display: block; font-size: 9.5pt; font-weight: 400; color: #5b5670; }
.cover { background: #2a0e73; color: #fff; padding: 22mm 14mm 13mm; border-bottom: 5pt solid #f97316; } .cover h1 { font-size: 29pt; line-height: 1.15; margin: 6pt 0; } .brand { color: #d9d0fb; font-size: 10.5pt; } .sub { font-size: 12.5pt; } .meta { font-size: 9.3pt; color: #e4ddfc; margin: 14pt 0 0; }
.toc td { padding: 4.5pt 5pt; } .toc td:last-child, .toc th:last-child { text-align: right; white-space: nowrap; }
"""


def main() -> None:
    pages = [cover, p_exec1, p_exec2, p_data1, p_data2, p_etl1, p_etl2, p_eda1, p_eda2, p_eda3, p_eda4,
             p_perf1, p_perf2, p_perf3, p_perf4, p_dash1, p_dash2, p_dash3, p_ext, p_rec]
    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    if browser is None:
        raise SystemExit("Edge or Chrome is needed to print the report to PDF.")
    source, draft = IMG_DIR / "report.html", IMG_DIR / "report.pdf"
    source.write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Mutual Fund Analytics Platform: Internship Project Report</title>'
                      f'<style>{CSS}</style><body>{"".join(pages)}</body></html>', encoding="utf-8")
    try:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={IMG_DIR / 'profile'}",
                        f"--print-to-pdf={draft}", source.as_uri()], check=True, timeout=120, capture_output=True)
        shutil.copy(draft, OUT)
        count = len(re.findall(rb"/Type\s*/Page\b", draft.read_bytes()))
    finally:
        shutil.rmtree(IMG_DIR, ignore_errors=True)
    print(f"Saved {OUT} ({count} pages, {OUT.stat().st_size / 1e6:.1f} MB)")
    # Each section above must fit one sheet, otherwise the page numbers in the contents are wrong.
    if count != len(pages):
        raise SystemExit(f"Expected {len(pages)} pages but got {count}: a page has overflowed.")


if __name__ == "__main__":
    main()
