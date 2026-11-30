"""Public edition with licensed national indicators and separate fictional scenarios."""

import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analysis.simulate import STRATEGIES, simulate
from decision_workflow import clear_screening, journey, render_objective, render_reporting, save_scenario, save_screening, set_market
from impact import FRAMEWORK_VERSION
from public_intelligence.findex import financial_access_gap_pct, load_findex
from public_intelligence.kiva import load_kiva_portfolio
from public_release.app import EXAMPLES, HISTOGRAM, STRATEGY_NAMES
from screening import LABELS, SCREENING_RULE_VERSION, classify
from ui import GREEN, NAVY, PAGES, brand, chart, insight, money, page_header, percent, percentage, section, setup

PROFILE = "public"
ASSESS = "Market Intelligence"
SCREEN = "Sustainable Finance"
ALLOCATE = "Capital Allocation"
REPORT = "Model Governance"
SCENARIO_SOURCE = "Capital360 authored fictional shortfall inputs"
SCENARIO_SCOPE = "Synthetic demonstration · fictional markets and invented amounts"


def navigate(page):
    st.session_state.public_page = page


def _remember(key):
    st.session_state[key] = st.session_state[f"_{key}"]


def _select(label, options, key, *, default=None, format_func=str, on_change=None):
    value = st.session_state.get(key)
    if value not in options:
        value = default
    widget = f"_{key}"
    chosen = st.selectbox(
        label, options, index=None if value is None else options.index(value),
        key=widget, format_func=format_func, on_change=on_change or _remember,
        args=(key,),
    )
    st.session_state[key] = chosen
    return chosen


def _change_sample(key):
    _remember(key)
    clear_screening(PROFILE)


def _load_context():
    try:
        return load_findex()
    except (OSError, ValueError):
        return None


def _load_portfolio():
    try:
        return load_kiva_portfolio()
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _portfolio_brief(portfolio):
    if not portfolio:
        return None
    meta, figures = portfolio["metadata"], portfolio["portfolio"]
    return {
        "basis": "public_portfolio_aggregate",
        "source": {"title": "Kiva · Data Science for Good: Kiva Crowdfunding, CC0", "url": meta["source_url"]},
        "period": meta["period"],
        "cohort": "Direct SDG 12 text-screen candidates across the historical Kiva portfolio",
        "total_records": figures["loans"],
        "records": figures["direct_candidates"],
        "shortfall_usd": figures["direct_historical_gap_usd"],
        "funded_usd": figures["direct_funded_usd"],
    }


def discover(context, portfolio):
    page_header("Executive Intelligence", "Set the question the institution will investigate before screening or scenario analysis.")
    render_objective(PROFILE)
    section("Evidence available in this edition")
    if context:
        metadata = context["metadata"]
        st.write(f"Global Findex provides national estimates for {len(context['countries'])} surveyed economies in {metadata['survey_year']}.")
    else:
        st.warning("The World Bank artifact is unavailable. The fictional workflow is still available.")
    if portfolio:
        figures = portfolio["portfolio"]
        section("Historical Kiva portfolio context", "Overall approved aggregates. These figures are separate from the selected economy and the synthetic scenarios.")
        a, b, c = st.columns(3)
        a.metric("Historical records", f"{figures['loans']:,}")
        b.metric("Recorded requested financing", money(figures["requested_usd"]))
        c.metric("Recorded crowdfunding", money(figures["funded_usd"]))
        a, b, c = st.columns(3)
        a.metric("Direct SDG 12 screen candidates", f"{figures['direct_candidates']:,}")
        b.metric("Recorded candidate crowdfunding", money(figures["direct_funded_usd"]))
        c.metric("Recorded positive candidate shortfalls", money(figures["direct_historical_gap_usd"]))
        st.caption(f"{portfolio['metadata']['period']} · USD · positive recorded shortfalls on candidate records. A stated-purpose screen is provisional.")
        categories = pd.DataFrame(portfolio["categories"]).rename(columns={
            "category": "Broad text-screen group", "loans": "Candidate records", "funded_usd": "Recorded funding (USD)",
        })
        section("Recorded funding by candidate category")
        groups = categories["Broad text-screen group"].str.replace("direct SDG 12 candidates", "direct candidates", regex=False)
        category_chart = go.Figure(go.Bar(
            x=categories["Recorded funding (USD)"], y=groups, orientation="h", marker_color=GREEN,
            customdata=categories["Candidate records"],
            hovertemplate="%{y}<br>%{customdata:,} candidates<br>$%{x:,.0f} recorded funding<extra></extra>",
        ))
        category_chart.update_xaxes(title="Recorded crowdfunding (USD)", tickprefix="$", tickformat="~s")
        chart(category_chart, 225, key="public_candidate_funding")
        st.caption(" · ".join(f"{row['Broad text-screen group']} · {row['Candidate records']:,} records · {money(row['Recorded funding (USD)'])}" for row in categories.to_dict('records')))
        comparison = portfolio.get("matched_comparison")
        if comparison:
            section("Matched historical comparison · 2014–2016")
            a, b, c = st.columns(3)
            a.metric("Screened candidates", percent(comparison["direct_rate"]))
            b.metric("Comparable other records", percent(comparison["comparison_rate"]))
            c.metric("Difference", f"{100 * (comparison['comparison_rate'] - comparison['direct_rate']):.2f} pp")
            st.caption(
                f"{comparison['direct_matched']:,} of {comparison['direct_eligible']:,} eligible screened records "
                f"were matched, with {comparison['comparison_matched']:,} other records across {comparison['matched_strata']:,} strata."
            )
            st.caption(comparison["scope"])
            st.caption("These candidate-weighted historical rates describe past activity. The comparison cannot establish causation, credit performance or current investment demand.")
        st.markdown(f"[Kiva release]({portfolio['metadata']['source_url']}) · [CC0 record]({portfolio['metadata']['licence_evidence_url']})")
    else:
        st.caption("Historical Kiva figures are unavailable in this package. The allocation workflow uses separately labelled fictional amounts.")
    st.button("Assess a surveyed economy", on_click=navigate, args=(ASSESS,))


def assess(context):
    page_header(ASSESS, "Compare national account measures before investigating a market-level research question.")
    if not context:
        st.warning("The standalone national survey artifact is missing or invalid. National estimates are unavailable.")
    else:
        meta = context["metadata"]
        markets = {market["code"]: market for market in context["countries"]}
        ordered = sorted(markets, key=lambda code: markets[code]["country"])
        initial = "NGA" if "NGA" in markets else None
        code = _select("Surveyed economy", ordered, "intelligence_country", default=initial, format_func=lambda code: markets[code]["country"])
        st.caption("Nigeria is the initial demonstration selection. Choose any surveyed economy.")
        selection = markets.get(code)
        st.caption(f"Actual national survey estimates · {meta['survey_year']} · {meta['population']}")
        if selection:
            fi = selection["fi_account_pct"]
            mobile = selection["mobile_money_account_pct"]
            a, b, c = st.columns(3)
            a.metric("Financial institution account ownership", percentage(fi))
            b.metric("Without a financial institution account", percentage(financial_access_gap_pct(selection)))
            c.metric("Mobile money account indicator", percentage(mobile))
            if mobile is None:
                st.info("The World Bank mobile money estimate is unavailable for this economy.")
            set_market(PROFILE, {
                "code": code, "name": selection["country"], "survey_year": meta["survey_year"],
                "fi_account_pct": fi, "mobile_money_pct": mobile,
                "indicator_definition": meta["definitions"]["fi_account_pct"],
                "mobile_money_definition": meta["definitions"]["mobile_money_account_pct"],
                "source": {"title": f"{meta['attribution']} · {meta['licence']}", "url": meta["release_url"]},
            })
            section("Compare account indicators")
            peer_codes = [item for item in ("GHA", "KEN", "ZAF") if item in markets and item != code]
            shown = [selection, *(markets[item] for item in peer_codes)]
            labels = [item["country"] for item in shown]
            market_chart = go.Figure([
                go.Bar(name="Financial institution", x=labels, y=[item["fi_account_pct"] for item in shown], marker_color=NAVY),
                go.Bar(name="Mobile money", x=labels, y=[item["mobile_money_account_pct"] for item in shown], marker_color=GREEN),
            ])
            market_chart.update_layout(barmode="group")
            market_chart.update_yaxes(title="Share of adults", ticksuffix="%", range=[0, 100])
            market_chart.update_traces(hovertemplate="%{x}<br>%{y:.2f}%")
            chart(market_chart, 270, key="public_account_comparison")
            st.caption("Illustrative comparisons with Ghana, Kenya and South Africa. Measures overlap and should be read separately. Missing bars are unavailable estimates.")
        else:
            set_market(PROFILE, None)
            st.info("Select a surveyed economy to attach its national context to the brief.")
        with st.expander("World Bank definitions and attribution"):
            for key, indicator in meta["indicators"].items():
                st.markdown(f"**{indicator['name']}**")
                st.write(meta["definitions"][key])
            st.write(meta["definitions"]["financial_access_gap_pct"])
            st.write(meta["attribution"])
            st.caption(meta["transformation"])
            st.markdown(f"[Country release]({meta['release_url']}) · [Survey methodology]({meta['methodology_url']}) · [CC BY 4.0]({meta['licence_url']})")
        st.download_button(
            "Download national indicators and definitions", json.dumps(context, indent=2, ensure_ascii=False),
            "capital360-findex-country-2024.json", mime="application/json", on_click="ignore",
        )
    st.caption("An economy change clears the attached screening, allocation and monitoring plan. These national estimates describe populations, and the fictional workflow stays separate.")
    st.button("Continue to fictional use of proceeds", on_click=navigate, args=(SCREEN,))


def screen():
    page_header(SCREEN, "Identify evidence an officer would need for a fictional use of proceeds.")
    key = "intelligence_screen_example"
    sample = _select("Fictional financing purpose", tuple(EXAMPLES), key, default=next(iter(EXAMPLES)), on_change=_change_sample)
    section("Proposed use of proceeds")
    st.write(EXAMPLES[sample])
    if st.button("Screen fictional example", type="primary"):
        outcome = classify(EXAMPLES[sample], None)
        save_screening(PROFILE, EXAMPLES[sample], outcome, "Human review required", sample=sample)
    current = journey(st.session_state, PROFILE)["screening"]
    if current:
        assessment = current["assessment"]
        section("Preliminary assessment")
        st.write(
            "This assessment highlights potential SDG 12 relevance based on the stated financing purpose and supporting excerpt. "
            "Final consideration should be based on institutional review and available evidence."
        )
        st.write(f"Rule assessment · {LABELS[assessment['rule']]}")
        st.write(f"Potential SDG alignment · {current['alignment']}")
        section("Supporting excerpt")
        if current["evidence"]:
            for item in current["evidence"]:
                st.write(f"{item['clause']} · {item['target']} · {item['status']}")
        else:
            st.caption("No qualifying excerpt was detected in this description.")
        section("Verification considerations")
        st.write("Review the financed activity, attributable spend, and supporting documentation before confirming eligibility or setting a monitoring target.")
        insight("Recommended next action", "Confirm the financed activity and supporting evidence before discussing eligibility or establishing a monitoring target.")
        st.button("Clear fictional assessment", on_click=clear_screening, args=(PROFILE,))
    st.caption("The example is unrelated to any person or historical financing record. Clean energy alone primarily relates to SDG 7.")
    st.button("Continue to synthetic allocation", on_click=navigate, args=(ALLOCATE,))


def allocate():
    page_header(ALLOCATE, "Compare the number of complete gaps covered and capital used under a hypothetical budget.")
    st.caption(SCENARIO_SCOPE)
    market_key, budget_key = "intelligence_scenario_market", "intelligence_budget_usd"
    all_markets = "All fictional markets"
    market = _select("Fictional scenario market", [all_markets, *sorted(HISTOGRAM.country.unique())], market_key, default=all_markets)
    budget = st.number_input("Hypothetical budget (USD)", min_value=0, max_value=10_000_000, step=1_000,
                             value=st.session_state.get(budget_key, 100_000),
                             key=f"_{budget_key}", on_change=_remember, args=(budget_key,))
    st.session_state[budget_key] = budget
    scenario_rows = HISTOGRAM if market == all_markets else HISTOGRAM.loc[HISTOGRAM.country.eq(market)]
    results = {strategy: simulate(scenario_rows, budget, strategy) for strategy in STRATEGIES}
    selected = _select("Strategy to include in the brief", STRATEGIES, "intelligence_strategy",
                       default=STRATEGIES[0], format_func=STRATEGY_NAMES.__getitem__)
    save_scenario(PROFILE, results[selected], STRATEGY_NAMES[selected], market, source=SCENARIO_SOURCE)
    table = pd.DataFrame([
        {"Strategy": STRATEGY_NAMES[strategy], "Complete gaps covered": result["fully_covered_records"],
         "Capital allocated (USD)": result["allocated_usd"], "Unspent budget (USD)": result["unused_usd"]}
        for strategy, result in results.items()
    ])
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        name: st.column_config.NumberColumn(format="dollar") for name in ("Capital allocated (USD)", "Unspent budget (USD)")
    })
    section("Budget utilisation and complete gaps covered")
    labels = ["Smallest first", "Largest feasible first"]
    budget_chart = go.Figure([
        go.Bar(name="Allocated", y=labels, x=table["Capital allocated (USD)"], orientation="h", marker_color=GREEN,
               customdata=table["Complete gaps covered"], hovertemplate="%{y}<br>$%{x:,.0f} allocated<br>%{customdata} gaps covered<extra></extra>"),
        go.Bar(name="Unspent", y=labels, x=table["Unspent budget (USD)"], orientation="h", marker_color="#BBCDD6",
               hovertemplate="%{y}<br>$%{x:,.0f} unspent<extra></extra>"),
    ])
    budget_chart.update_layout(barmode="stack")
    budget_chart.update_xaxes(title="Hypothetical budget (USD)", tickprefix="$", tickformat="~s")
    chart(budget_chart, 225, key="public_budget_utilisation")
    for label, row in zip(labels, table.to_dict("records")):
        used = percent(row["Capital allocated (USD)"] / budget, 1) if budget else "Unavailable at zero budget"
        st.caption(f"{label} · {row['Complete gaps covered']:,} complete gaps · {used} utilised")
    concentration = journey(st.session_state, PROFILE)["scenario"]["concentration"]
    if concentration:
        section("Category concentration · selected strategy")
        concentration_chart = go.Figure(go.Bar(
            x=[row["share_pct"] for row in concentration], y=[row["label"] for row in concentration],
            orientation="h", marker_color=GREEN, customdata=[row["allocated_usd"] for row in concentration],
            hovertemplate="%{y}<br>%{x:.1f}% of allocation<br>$%{customdata:,.0f}<extra></extra>",
        ))
        concentration_chart.update_xaxes(title="Share of allocated capital", ticksuffix="%", range=[0, 100])
        chart(concentration_chart, 215, key="public_category_concentration")
    if not any(item["allocated_usd"] for item in results.values()):
        st.info("No complete synthetic gaps fit the current budget and scope.")
    st.caption("Smallest first targets breadth. Largest feasible first is a greedy comparison. The scenario uses fictional gaps independent of the surveyed economy.")
    st.download_button(
        "Download synthetic scenario comparison",
        table.assign(data_basis=SCENARIO_SCOPE, budget_usd=budget, fictional_market=market).to_csv(index=False),
        "capital360_synthetic_allocation.csv", mime="text/csv", on_click="ignore",
    )
    st.button("Continue to verification and reporting", on_click=navigate, args=(REPORT,))


def governance(context, portfolio):
    page_header(REPORT, "Document evidence, verification steps and the current institutional research selections.")
    section("Evidence and data sources")
    insight("Evidence boundaries", "National survey estimates, published portfolio aggregates, fictional screening and synthetic allocation are separate sources of context.")
    section("Screening methodology and oversight")
    st.write("Public screening configuration: Rule-based evidence assessment with human review. The fitted ML model is excluded from this edition.")
    st.info("Independent human validation remains pending.")
    st.caption("A reserved set, two-reviewer protocol, attestations and an adjudication process are prepared. Reviewing a proposed activity is separate from evaluating the screening system.")
    section("Software quality assurance")
    st.caption("Regression tests check software behaviour, disclosure and calculations. Development benchmark agreement and independent model performance are separate evidence.")
    versions = {
        "National survey artifact": context["metadata"]["dataset_version"] if context else "Unavailable",
        "Screening decision": SCREENING_RULE_VERSION,
        "Monitoring": FRAMEWORK_VERSION,
        "Scenario profile": "Capital360 synthetic scenario v1",
    }
    if portfolio:
        versions["Historical analysis"] = portfolio["metadata"]["analysis_version"]
    with st.expander("Technical traceability"):
        for component, version in versions.items():
            st.write(f"{component} · {version}")
    render_reporting(PROFILE, versions, portfolio_evidence=_portfolio_brief(portfolio))


def main():
    setup()
    current = st.session_state.setdefault("public_page", "Executive Intelligence")
    with st.sidebar:
        brand()
        st.caption("Smarter Capital. Sustainable Impact.")
        with st.container(key="workspace_navigation"):
            for page, icon in PAGES.items():
                st.button(page, icon=icon, width="stretch", key=f"intelligence_nav_{page}",
                          type="primary" if page == current else "secondary", on_click=navigate, args=(page,))
        st.caption("Public intelligence edition · provisional screening and synthetic allocation")
    context, portfolio = _load_context(), _load_portfolio()
    brand("Public intelligence edition", "National survey · historical aggregates · fictional scenarios")
    if context is None:
        set_market(PROFILE, None)
    if current == ASSESS:
        assess(context)
    elif current == SCREEN:
        screen()
    elif current == ALLOCATE:
        allocate()
    elif current == REPORT:
        governance(context, portfolio)
    else:
        discover(context, portfolio)


if __name__ == "__main__":
    main()
