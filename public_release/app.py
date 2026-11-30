"""Synthetic-only Capital360 workflow for a clean public release."""

import pandas as pd
import plotly.express as px
import streamlit as st

from analysis.simulate import STRATEGIES, simulate
from screening import LABELS, SCREENING_RULE_VERSION, classify
from ui import GREEN, PAGES, chart, insight, money, page_header, section, setup

SCENARIO = "Synthetic demonstration · fictional markets and illustrative amounts"
HISTOGRAM = pd.DataFrame(
    [
        ("Cedar District", "Water efficiency", 750, 24),
        ("Cedar District", "Recycling and reuse", 1200, 24),
        ("Harbour District", "Recycling and reuse", 5000, 12),
        ("Harbour District", "Food loss prevention", 2500, 7),
        ("Pine District", "Waste-to-resource", 3500, 9),
        ("Pine District", "Water efficiency", 4000, 8),
    ],
    columns=["country", "category", "gap", "count"],
)
EXAMPLES = {
    "Explicit recycling activity": "Purchase equipment to collect and recycle plastic waste.",
    "Ambiguous working capital": "Our eco-friendly business seeks general working capital for expansion.",
    "Contradictory purpose": "Purchase equipment for recycling plastic waste. However, the loan will fund clothing inventory only.",
}
STRATEGY_NAMES = {
    "smallest_first": "Smallest gaps first",
    "largest_first": "Largest feasible gaps first",
}


def navigate(page):
    st.session_state.public_page = page


def open_allocation(market):
    st.session_state.public_allocation_market = market
    navigate("Capital Allocation")


def research_overview(histogram):
    page_header("Executive Intelligence", "Review the sample financing mix and choose a market for investigation.")
    a, b, c = st.columns(3)
    a.metric("Fictional records", f"{histogram['count'].sum():,}")
    b.metric("Fictional markets", str(histogram.country.nunique()))
    c.metric("Synthetic shortfall", money(histogram.amount.sum()))
    section("Synthetic shortfall by use of proceeds")
    grouped = histogram.groupby("category", as_index=False).amount.sum().sort_values("amount")
    fig = px.bar(
        grouped, x="amount", y="category", orientation="h", color_discrete_sequence=[GREEN],
        labels={"amount": "Synthetic shortfall (USD)", "category": ""},
    )
    fig.update_xaxes(tickprefix="$", tickformat="~s")
    fig.update_traces(hovertemplate="<b>%{y}</b><br>Synthetic shortfall: $%{x:,.0f}<extra></extra>")
    chart(fig, 310, key="public_overview")
    st.button("Review fictional markets", on_click=navigate, args=("Market Intelligence",))


def market_analysis(histogram):
    page_header("Market Intelligence", "Compare fictional financial access context and financing shortfalls.")
    data = histogram.groupby("country", as_index=False).agg(
        sample_records=("count", "sum"), synthetic_shortfall_usd=("amount", "sum")
    )
    data["illustrative_without_fi_account_pct"] = data.country.map({"Cedar District": 42, "Harbour District": 58})
    data["illustrative_coverage"] = data.illustrative_without_fi_account_pct.notna().map(
        {True: "Fictional estimate", False: "Estimate omitted for the demonstration"}
    )
    names = data.country.tolist()
    chosen = st.selectbox("Review fictional market", names, key="_public_market")
    known = data.dropna(subset=["illustrative_without_fi_account_pct"])
    fig = px.scatter(
        known, x="synthetic_shortfall_usd", y="illustrative_without_fi_account_pct", size="sample_records",
        hover_name="country", size_max=32, color_discrete_sequence=[GREEN],
        labels={
            "synthetic_shortfall_usd": "Synthetic shortfall (USD)",
            "illustrative_without_fi_account_pct": "Illustrative without FI account (%)",
            "sample_records": "Fictional records",
        },
    )
    fig.update_xaxes(tickprefix="$")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    chart(fig, 295, key="public_market_chart")
    section("Fictional market comparison")
    st.dataframe(data, hide_index=True, width="stretch")
    st.caption("Bubble area represents fictional records. An omitted example remains in the comparison table.")
    st.button("Open market in synthetic allocation", on_click=open_allocation, args=(chosen,))
    st.download_button(
        "Download synthetic market comparison",
        data.assign(data_basis=SCENARIO).to_csv(index=False), "capital360_synthetic_markets.csv",
        mime="text/csv", on_click="ignore",
    )


def screen_example():
    page_header("Sustainable Finance", "Read rule evidence on fictional use-of-proceeds examples and identify due diligence.")
    example = st.selectbox("Fictional financing purpose", list(EXAMPLES))
    text = EXAMPLES[example]
    st.write(text)
    outcome = classify(text, None)
    st.warning("Human review required. The public preview uses frozen rule evidence without fitted model inference.")
    st.write(f"Rule assessment · {LABELS[outcome['rule']]}")
    st.write(f"Candidate scope · {outcome['scope']}")
    if outcome["evidence"]:
        evidence = pd.DataFrame(outcome["evidence"])
        st.dataframe(evidence, hide_index=True, width="stretch")
    else:
        st.info("The wording supplied no narrow evidence phrase.")
    insight("Evidence to request", "Confirm the financed activity, supporting records and the attributable share of spend.")
    st.button("Review the evidence boundaries", on_click=navigate, args=("Model Governance",))


def capital_replay(histogram):
    page_header("Capital Allocation", "Compare two complete-gap strategies using synthetic inputs and a hypothetical budget.")
    a, b = st.columns(2)
    budget = a.number_input("Hypothetical budget (USD)", min_value=0, max_value=10_000_000, value=100_000, step=1_000)
    markets = ["All fictional markets", *sorted(histogram.country.unique())]
    default_market = st.session_state.get("public_allocation_market", markets[0])
    market = b.selectbox("Fictional market", markets, index=markets.index(default_market))
    chosen = histogram if market == markets[0] else histogram.loc[histogram.country.eq(market)]
    results = [simulate(chosen, budget, strategy) for strategy in STRATEGIES]
    table = pd.DataFrame([
        {
            "Strategy": STRATEGY_NAMES[result["strategy"]],
            "Complete gaps covered": result["fully_covered_records"],
            "Hypothetical dollars used (USD)": result["allocated_usd"],
            "Unused budget (USD)": result["unused_usd"],
        }
        for result in results
    ])
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        name: st.column_config.NumberColumn(format="dollar") for name in table if name.endswith("(USD)")
    })
    if not any(result["allocated_usd"] for result in results):
        st.info("No complete synthetic gaps fit the budget for this selection.")
    st.caption("Smallest first targets the number of complete gaps. Largest feasible first is a greedy benchmark. Equal amounts are ordered by market and then by category.")
    st.download_button(
        "Download synthetic scenario comparison",
        table.assign(data_basis=SCENARIO, budget_usd=budget, fictional_market=market).to_csv(index=False),
        "capital360_synthetic_allocation.csv", mime="text/csv", on_click="ignore",
    )


def model_review():
    page_header("Model Governance", "Understand what the public demonstration can support.")
    st.info("Independent human validation remains pending for the screening system.")
    section("Evidence used in this preview")
    st.write(f"Rule evidence uses {SCREENING_RULE_VERSION}. All public screening examples route to human review.")
    st.write("The market inputs are fictional and the financing scenarios are hypothetical. This preview reports no national survey estimates or model performance.")
    insight("Post-financing review", "Record the verified use of funds, activity baseline, evidence owner and follow-up measurement before making outcome claims.")


def main():
    setup()
    st.session_state.setdefault("public_page", "Executive Intelligence")
    current = st.session_state.public_page
    with st.sidebar:
        st.markdown("## Capital360")
        st.caption("Smarter Capital. Sustainable Impact.")
        with st.container(key="workspace_navigation"):
            for page, icon in PAGES.items():
                st.button(
                    page, icon=icon, width="stretch", key=f"public_nav_{page}",
                    type="primary" if page == current else "secondary",
                    on_click=navigate, args=(page,),
                )
    st.caption(SCENARIO)
    histogram = HISTOGRAM.assign(amount=HISTOGRAM.gap * HISTOGRAM["count"])
    if current == "Executive Intelligence":
        research_overview(histogram)
    elif current == "Market Intelligence":
        market_analysis(histogram)
    elif current == "Sustainable Finance":
        screen_example()
    elif current == "Capital Allocation":
        capital_replay(histogram)
    else:
        model_review()


if __name__ == "__main__":
    main()
