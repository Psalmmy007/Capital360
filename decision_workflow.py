"""Session-scoped selections and exports for the institutional workflow."""

from collections import Counter

import streamlit as st

from decision_brief import render_brief
from impact_ui import clear_monitoring, render_integration_summary, render_monitoring
from ui import section

WORKFLOW = "Discover → Assess → Screen → Allocate → Verify → Report"
RESEARCH_OBJECTIVES = (
    "Assess a circular-economy financing pilot",
    "Compare market access and product design constraints",
    "Decide what verification evidence to request",
)
VERIFICATION = {
    0: "Request a more specific use of proceeds before making an environmental assessment.",
    1: "Clarify the financed activity, attributable spend and supporting documentation with an officer.",
    2: "Verify the activity and attributable expenditure against invoices or supplier records, then agree a baseline.",
}


def journey(state, profile):
    if profile not in ("research", "public"):
        raise ValueError("Choose the research or public decision workflow.")
    return state.setdefault(f"decision_journey_{profile}", {
        "objective": None, "market": None, "screening": None, "scenario": None,
    })


def _market_identity(market):
    return (market.get("code", market["name"]), market.get("survey_year")) if market else None


def record_market(state, profile, market):
    """An assessment and scenario belong to the market selection under which they were recorded."""
    current = journey(state, profile)
    changed = _market_identity(market) != _market_identity(current["market"])
    current["market"] = market
    if changed:
        current.update(screening=None, scenario=None)
    return changed


def set_market(profile, market):
    if record_market(st.session_state, profile, market):
        clear_monitoring(profile)


def clear_screening(profile):
    current = journey(st.session_state, profile)
    if current["screening"] is not None:
        current["screening"] = None
        clear_monitoring(profile)


def save_screening(profile, description, assessment, result, *, sample=None, basis=None):
    current = journey(st.session_state, profile)
    record = {
        "basis": basis or ("research_session" if profile == "research" else "fictional_example"),
        "description": description,
        "result": result,
        "alignment": assessment["scope"],
        "evidence": assessment["evidence"],
        "verification": VERIFICATION[assessment["decision"]],
        "sample": sample,
        "assessment": assessment,
    }
    if current["screening"] != record:
        clear_monitoring(profile)
    current["screening"] = record


def save_scenario(profile, result, strategy, scope, *, source, period=None):
    """Use simulator totals and the selected strategy's category shares."""
    totals = Counter()
    for row in result["allocation"]:
        totals[row["category"]] += row["allocated_usd"]
    allocated = result["allocated_usd"]
    concentration = [
        {"label": name, "allocated_usd": amount, "share_pct": 100 * amount / allocated}
        for name, amount in sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    ] if allocated else []
    journey(st.session_state, profile)["scenario"] = {
        "basis": "historical_replay" if profile == "research" else "synthetic",
        "market": scope,
        "strategy": strategy,
        "budget_usd": result["budget_usd"],
        "complete_gaps": result["fully_covered_records"],
        "allocated_usd": allocated,
        "unspent_usd": result["unused_usd"],
        "concentration": concentration,
        "source": source,
        "period": period,
    }


def _remember_objective(profile, key):
    journey(st.session_state, profile)["objective"] = st.session_state[key]


def render_objective(profile):
    current = journey(st.session_state, profile)
    key = f"_decision_objective_{profile}"
    control = {"key": key, "on_change": _remember_objective, "args": (profile, key)}
    if profile == "public":
        chosen = st.selectbox("Research objective", RESEARCH_OBJECTIVES,
                              index=RESEARCH_OBJECTIVES.index(current["objective"] or RESEARCH_OBJECTIVES[0]), **control)
        current["objective"] = chosen
    else:
        st.text_input("Research objective", value=current["objective"] or "", max_chars=180,
                      placeholder=RESEARCH_OBJECTIVES[0], **control)
    st.caption(WORKFLOW)


def render_reporting(profile, versions, *, portfolio_evidence=None, clear_assessment=None):
    current = journey(st.session_state, profile)
    screening = current["screening"]
    preferred = tuple(dict.fromkeys(
        row["target"].removeprefix("SDG ")
        for row in screening["evidence"]
        if row["status"] == "Stated" and row["target"].startswith("SDG 12.")
    )) if screening else ()
    plans = render_monitoring(profile=profile, preferred_targets=preferred)
    section("Institutional Decision Brief", "Download a printable record of the selections and assessments in this session.")
    slots = {
        "Market": current["market"]["name"] if current["market"] else "Not selected",
        "Screening": screening["result"] if screening else "Not completed",
        "Scenario": current["scenario"]["strategy"] if current["scenario"] else "Not selected",
        "Monitoring": f"{len(plans)} proposed indicators" if plans else "Not selected",
    }
    st.markdown(" · ".join(f"**{label}** {value}" for label, value in slots.items()))
    if screening:
        st.button("Clear current assessment", key=f"clear_brief_{profile}", on_click=clear_assessment or clear_screening,
                  args=() if clear_assessment else (profile,))
    try:
        document = render_brief(
            profile, objective=current["objective"] or "", market=current["market"], screening=screening,
            scenario=current["scenario"], monitoring=plans, versions=versions, portfolio_evidence=portfolio_evidence,
        )
    except ValueError:
        st.error("The current evidence could not be reconciled. Revisit the market, screening and allocation selections.")
        return
    st.download_button(
        "Download Institutional Decision Brief", document, f"capital360-{profile}-decision-brief.html",
        mime="text/html", key=f"download_decision_brief_{profile}", on_click="ignore",
    )
    st.caption("Open the HTML locally and use your browser’s Print command to save it as a PDF. The brief supports internal review.")
    render_integration_summary()
