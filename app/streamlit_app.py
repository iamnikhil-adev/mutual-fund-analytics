"""Browser version of the dashboard. Run: streamlit run app/streamlit_app.py"""

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from recommender import recommend_funds  # noqa: E402

DATA = ROOT / "data" / "processed"
VIOLET, ORANGE = "#5B3FD6", "#F97316"
px.defaults.color_discrete_sequence = [VIOLET, ORANGE, "#0F9D8A", "#C026D3", "#A78BFA", "#8A6D3B", "#1F1147", "#FDBA74", "#5EEAD4", "#94A3B8"]
LABELS = {"date": "", "fund_house": "", "aum_lakh_crore": "₹ lakh crore", "cagr_pct": "CAGR %", "volatility_ann_pct": "Volatility %", "sub_category": "Category",
          "aum_crore": "AUM (₹ Cr)", "amount_inr": "₹", "state": "", "age_group": "Age group", "transaction_date": "", "category": "", "net_inflow_crore": "₹ crore"}
px.defaults.template = "plotly_white"
st.set_page_config("Bluestock Mutual Fund Analytics", str(ROOT / "assets/bluestock-logo.png"), layout="wide")


@st.cache_data
def load(name: str, dates: str | None = None) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv", parse_dates=[dates] if dates else None)


logo, title = st.columns([1, 11], vertical_alignment="center")
logo.image(str(ROOT / "assets/bluestock-logo.png"), width=80)
title.title("Mutual Fund Analytics")
st.caption("NAV and investor data are simulated. Nothing here is investment advice.")
industry, performance, investors, trends = st.tabs(["Industry", "Fund performance", "Investors", "SIP and flows"])

with industry:
    aum, folios, sip = load("clean_aum_by_fund_house"), load("clean_industry_folio_count"), load("clean_monthly_sip_inflows")
    dates = sorted(aum.date.unique(), reverse=True)
    day = st.selectbox("Reporting date", dates)
    now = aum[aum.date == day].sort_values("aum_lakh_crore")
    for col, (label, value) in zip(st.columns(4), [("Tracked AUM", f"₹{now.aum_lakh_crore.sum():.2f} L Cr"), ("Peak SIP inflow", f"₹{sip.sip_inflow_crore.max():,} Cr"),
                                                   ("Latest folios", f"{folios.total_folios_crore.iloc[-1]} Cr"), ("Schemes, 10 houses", f"{now.num_schemes.sum():,}")]):
        col.metric(label, value)
    left, right = st.columns(2)
    left.plotly_chart(px.line(aum.groupby("date", as_index=False).aum_lakh_crore.sum(), x="date", y="aum_lakh_crore", markers=True, labels=LABELS, title="AUM of the ten tracked houses (₹ L Cr)"))
    right.plotly_chart(px.bar(now, x="aum_lakh_crore", y="fund_house", orientation="h", labels=LABELS, title=f"AUM by fund house, {day} (₹ L Cr)"))

with performance:
    fund, score, metrics = load("clean_fund_master"), load("fund_scorecard"), load("scheme_metrics_day4")
    a, b, c = st.columns(3)
    houses = a.multiselect("Fund house", sorted(fund.fund_house.unique()))
    kinds = b.multiselect("Category", sorted(fund.sub_category.unique()))
    plans = c.multiselect("Plan", sorted(fund.plan.unique()))
    keep = fund[(fund.fund_house.isin(houses) | (not houses)) & (fund.sub_category.isin(kinds) | (not kinds)) & (fund.plan.isin(plans) | (not plans))]
    if keep.empty:
        st.info("No scheme matches these filters. Remove one to see results.")
    else:
        view = keep[["amfi_code", "sub_category", "plan"]].merge(metrics, on="amfi_code").merge(load("clean_performance")[["amfi_code", "aum_crore"]], on="amfi_code")
        left, right = st.columns(2)
        left.plotly_chart(px.scatter(view, x="cagr_pct", y="volatility_ann_pct", size="aum_crore", color="sub_category", hover_name="scheme_name", labels=LABELS, title="Return against risk, sized by AUM"))
        chosen = right.selectbox("Compare a fund with Nifty 100", keep.sort_values("scheme_name").scheme_name)
        code = keep.loc[keep.scheme_name == chosen, "amfi_code"].iloc[0]
        nav = load("clean_nav", "date").query("amfi_code == @code").set_index("date").nav
        index = load("clean_benchmark_indices", "date").query("index_name == 'NIFTY100'").set_index("date").close_value
        right.plotly_chart(go.Figure([go.Scatter(x=s.index, y=s / s.iloc[0] * 100, name=n, line_color=k) for s, n, k in ((nav, "Fund", VIOLET), (index, "Nifty 100", ORANGE))]).update_layout(title="Growth of 100", template="plotly_white"))
        st.dataframe(score[score.amfi_code.isin(keep.amfi_code)].set_index("rank").drop(columns="amfi_code"))
    st.subheader("Recommender")
    st.dataframe(recommend_funds(st.radio("Risk appetite", ["Low", "Moderate", "High"], index=1, horizontal=True)), hide_index=True)

with investors:
    tx = load("clean_transactions", "transaction_date")
    a, b, c = st.columns(3)
    states, ages, tiers = (col.multiselect(label, sorted(tx[key].unique())) for col, label, key in ((a, "State", "state"), (b, "Age group", "age_group"), (c, "City tier", "city_tier")))
    tx = tx[(tx.state.isin(states) | (not states)) & (tx.age_group.isin(ages) | (not ages)) & (tx.city_tier.isin(tiers) | (not tiers))]
    if tx.empty:
        st.info("No transactions match these filters. Remove one to see results.")
    else:
        left, right = st.columns(2)
        left.plotly_chart(px.bar(tx.groupby("state", as_index=False).amount_inr.sum().sort_values("amount_inr"), x="amount_inr", y="state", orientation="h", labels=LABELS, title="Transaction value by state (₹)"))
        right.plotly_chart(px.pie(tx, names="transaction_type", values="amount_inr", hole=0.55, title="Value by transaction type"))
        left.plotly_chart(px.bar(tx[tx.transaction_type == "SIP"].groupby("age_group", as_index=False).amount_inr.mean(), x="age_group", y="amount_inr", labels=LABELS, title="Average SIP by age group (₹)"))
        right.plotly_chart(px.line(tx.groupby(tx.transaction_date.dt.strftime("%Y-%m")).size().rename("transactions").reset_index(), x="transaction_date", y="transactions", labels=LABELS, title="Transactions per month"))

with trends:
    sip = load("clean_monthly_sip_inflows", "month")
    nifty = load("clean_benchmark_indices", "date").query("index_name == 'NIFTY50'").set_index("date").close_value.resample("MS").last().loc[:"2025-12"]
    fig = go.Figure([go.Bar(x=sip.month, y=sip.sip_inflow_crore, name="SIP inflow (₹ Cr)", marker_color="#A78BFA"),
                     go.Scatter(x=nifty.index, y=nifty, name="Nifty 50", yaxis="y2", line_color=ORANGE)])
    st.plotly_chart(fig.update_layout(title="SIP inflow and Nifty 50", yaxis2=dict(overlaying="y", side="right", showgrid=False), legend_orientation="h", template="plotly_white"))
    flows = load("clean_category_inflows")
    left, right = st.columns(2)
    grid = flows[~flows.category.isin(["Liquid", "Short Duration"])].pivot(index="category", columns="month", values="net_inflow_crore")
    left.plotly_chart(px.imshow(grid, color_continuous_scale="Purples", aspect="auto", title="Net inflow by category and month (₹ Cr, excluding Liquid and Short Duration)"))
    right.plotly_chart(px.bar(flows.groupby("category", as_index=False).net_inflow_crore.sum().nlargest(5, "net_inflow_crore").iloc[::-1], x="net_inflow_crore", y="category", orientation="h", labels=LABELS, title="Top five categories, FY2024-25 (₹ Cr)"))
