"""Profile-scoped Streamlit controls for an institutional monitoring plan."""

import streamlit as st

from impact import INDICATORS, REPORTING_PERIODS, monitoring_plan


def _namespace(profile):
    if profile not in {"research", "public"}:
        raise ValueError("Choose a research or public monitoring profile.")
    return f"monitoring_{profile}"


def monitoring_plans(state, profile):
    """Return only explicitly saved plans, recomputed from validated raw inputs."""
    saved = state.get(f"{_namespace(profile)}_plans", {})
    return [monitoring_plan(indicator_id, **values) for indicator_id, values in saved.items()]


def clear_monitoring(profile):
    """Discard associated plans and give subsequent editors fresh widget keys."""
    namespace = _namespace(profile)
    st.session_state.pop(f"{namespace}_plans", None)
    st.session_state.pop(f"{namespace}_selection", None)
    st.session_state[f"{namespace}_revision"] = st.session_state.get(f"{namespace}_revision", 0) + 1


def _remove_plan(namespace, indicator_id):
    saved = st.session_state.get(f"{namespace}_plans", {})
    st.session_state[f"{namespace}_plans"] = {
        key: values for key, values in saved.items() if key != indicator_id
    }
    st.session_state[f"{namespace}_revision"] = st.session_state.get(f"{namespace}_revision", 0) + 1


def _suggested_indicator(preferred_targets):
    if isinstance(preferred_targets, str):
        preferred_targets = (preferred_targets,)
    targets = {str(target).removeprefix("SDG ") for target in preferred_targets or ()}
    return next((key for key, item in INDICATORS.items() if item.target in targets), next(iter(INDICATORS)))


def _plain_value(value, unit):
    return "Unavailable" if value is None else f"{value:,.12g} {unit}"


def _show_plan(plan):
    difference = plan["difference"]
    delta = "Unavailable until both values are entered"
    if difference is not None:
        delta = f"{difference:+,.12g} {plan['difference_unit']}"
    st.markdown(f"**{plan['indicator']} · SDG {plan['target']}**")
    st.caption(
        f"Baseline {_plain_value(plan['baseline'], plan['unit'])} · "
        f"Proposed target {_plain_value(plan['proposed_target'], plan['unit'])} · "
        f"Target minus baseline {delta} · {plan['reporting_period']}"
    )


def render_monitoring(*, profile, preferred_targets=()):
    """Render the proposed monitoring editor and return its saved brief payload."""
    namespace = _namespace(profile)
    revision = st.session_state.get(f"{namespace}_revision", 0)
    choices = list(INDICATORS)
    selection_key = f"{namespace}_selection"
    previous = st.session_state.get(selection_key) or _suggested_indicator(preferred_targets)
    if previous not in INDICATORS:
        previous = _suggested_indicator(preferred_targets)

    st.subheader("Plan post-financing verification")
    st.caption(
        "Choose project-level indicators with a comparable baseline and a proposed target. "
        "Entered values are planning inputs. This plan records no measured environmental outcomes."
    )
    indicator_id = st.selectbox(
        "Monitoring indicator", choices, index=choices.index(previous),
        format_func=lambda key: f"SDG {INDICATORS[key].target} · {INDICATORS[key].name}",
        key=f"{namespace}_indicator_{revision}",
    )
    st.session_state[selection_key] = indicator_id
    indicator = INDICATORS[indicator_id]
    st.write(indicator.definition)
    st.caption(
        f"Unit {indicator.unit} · Evidence {indicator.verification_evidence} · "
        f"Responsible party {indicator.responsible_party}"
    )
    st.caption(indicator.limitations)

    saved_key = f"{namespace}_plans"
    saved = st.session_state.get(saved_key, {})
    values = saved.get(indicator_id, {})
    widget = f"{namespace}_{revision}_{indicator_id}"
    numeric_options = {"min_value": 0, "step": 1} if indicator.unit == "products" else {
        "min_value": 0.0, "step": 0.1, "format": "%.6f",
    }
    if indicator.unit == "%":
        numeric_options["max_value"] = 100.0
    numeric_type = int if indicator.unit == "products" else float

    with st.form(f"{widget}_form"):
        left, right = st.columns(2)
        baseline = left.number_input(
            f"Baseline ({indicator.unit})",
            value=None if values.get("baseline") is None else numeric_type(values["baseline"]),
            key=f"{widget}_baseline", **numeric_options,
        )
        proposed_target = right.number_input(
            f"Proposed target ({indicator.unit})",
            value=None if values.get("proposed_target") is None else numeric_type(values["proposed_target"]),
            key=f"{widget}_target", **numeric_options,
        )
        reporting_period = st.selectbox(
            "Reporting period", REPORTING_PERIODS,
            index=REPORTING_PERIODS.index(values.get("reporting_period", "Quarterly")),
            key=f"{widget}_period",
        )
        verification_evidence = st.text_input(
            "Proposed verification evidence", value=values.get("verification_evidence") or "", max_chars=180,
            placeholder=indicator.verification_evidence, key=f"{widget}_evidence",
            help="Optional. Describe the records an officer should check. Avoid personal information.",
        )
        save = st.form_submit_button("Save monitoring indicator")
    if save:
        proposed = {"baseline": baseline, "proposed_target": proposed_target, "reporting_period": reporting_period,
                    "verification_evidence": verification_evidence}
        try:
            monitoring_plan(indicator_id, **proposed)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.session_state[saved_key] = {**saved, indicator_id: proposed}
            st.success("Proposed indicator saved to the current brief.")

    plans = monitoring_plans(st.session_state, profile)
    if plans:
        st.markdown("**Proposed indicators in the current brief**")
        for plan in plans:
            _show_plan(plan)
        if indicator_id in st.session_state.get(saved_key, {}):
            st.button(
                "Remove selected indicator", on_click=_remove_plan, args=(namespace, indicator_id),
                key=f"{widget}_remove",
            )
    else:
        st.caption("Save an indicator to include it in the Institutional Decision Brief.")
    st.caption("Confirm project boundaries, matched reporting dates and evidence ownership before monitoring. Clean energy alone primarily relates to SDG 7.")
    return plans


def render_integration_summary():
    with st.expander("Proposed institutional integration"):
        st.write(
            "An institution could validate application records from its lending systems, review analytics and "
            "screening evidence, compare scenarios and retain the decision brief for impact monitoring. "
            "Staff would own verification and financing approvals."
        )
        st.caption(
            "Proposed evidence feed · application reference, market code, financing purpose, amount, currency, "
            "application date, category, evidence status and verification status."
        )
        st.caption(
            "Integration design only. The current application uses local inputs and has no production "
            "connections, data uploads or transaction execution."
        )
        st.caption("Blueprint and fictional data contract · docs/INSTITUTIONAL_INTEGRATION.md")
