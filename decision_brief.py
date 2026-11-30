"""Render a self-contained Institutional Decision Brief from current app selections."""

from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
from urllib.parse import urlsplit


_WAT = timezone(timedelta(hours=1), name="WAT")
_MARK = Path(__file__).resolve().parent / "assets" / "capital360-mark.svg"
_PROFILES = {"research": "Research workspace", "public": "Public intelligence preview"}
_SCOPE = {
    "research": (
        "Uses the research workspace's selected aggregate evidence. Treat this download as internal research and "
        "review publication permissions before sharing."
    ),
    "public": (
        "National survey estimates provide market context. Financing scenarios use synthetic inputs, and "
        "screening uses fictional examples with rule evidence and human review."
    ),
}
_STYLE = """
@page { size: A4; margin: 15mm 16mm; }
:root { color-scheme: light; font: 16px/1.5 system-ui, sans-serif; color: #0c1e2b; background: #edf2f5; }
* { box-sizing: border-box; }
body { margin: 0; }
main { max-width: 960px; margin: 36px auto; padding: 42px; background: #fff; }
header { border-top: 6px solid #087f5b; border-bottom: 1px solid #c7d4dc; padding: 20px 0 17px; }
.wordmark { display: flex; align-items: center; gap: .55rem; font-size: 1.26rem; font-weight: 800; letter-spacing: .015em; }
.wordmark svg { width: 30px; height: 30px; flex: none; }
.wordmark .accent, .profile { color: #087f5b; }
.eyebrow { margin: 0; color: #43586a; font-size: .83rem; }
.profile { font-size: .82rem; font-weight: 750; }
h1, h2, h3 { line-height: 1.18; break-after: avoid; }
h1 { margin: 16px 0 7px; font-size: clamp(1.75rem, 5vw, 2.55rem); letter-spacing: -.045em; }
h2 { margin: 0 0 10px; font-size: 1.22rem; }
h3 { margin: 10px 0 6px; font-size: 1rem; }
p { margin: 0 0 8px; }
.meta { display: flex; gap: 6px 16px; flex-wrap: wrap; margin-top: 14px; }
.section { border-bottom: 1px solid #d9e3e9; padding: 16px 0; }
.facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 7px 14px; margin: 7px 0; }
.facts div { min-width: 0; overflow-wrap: anywhere; break-inside: avoid; }
dt { font-size: .81rem; color: #43586a; }
dd { margin: 0; font-weight: 625; }
.note { color: #43586a; font-size: .86rem; overflow-wrap: anywhere; }
.unavailable { color: #43586a; }
.callout { border-left: 3px solid #087f5b; padding: 5px 10px; margin: 9px 0; background: #f2f8f5; }
.user-text { white-space: pre-wrap; overflow-wrap: anywhere; }
table { width: 100%; border-collapse: collapse; font-size: .86rem; }
thead { text-align: left; display: table-header-group; }
th, td { padding: 5px 8px 5px 0; border-bottom: 1px solid #e2eaf0; vertical-align: top; overflow-wrap: anywhere; }
th:last-child, td:last-child { padding-right: 0; }
tr { break-inside: avoid; }
.number, .number :is(th, td) { font-variant-numeric: tabular-nums; }
.indicator { border-top: 1px solid #e2eaf0; padding: 7px 0; }
.indicator:first-of-type { border-top: 0; }
.brief-summary { margin: 0; padding-inline-start: 1.2rem; }
.brief-summary li { margin: .25rem 0; }
.budget-utilisation { display: flex; align-items: center; gap: .6rem; font-variant-numeric: tabular-nums; }
.budget-utilisation meter { width: min(14rem, 100%); accent-color: #087f5b; }
footer { padding-top: 12px; color: #43586a; font-size: .82rem; }
a { color: #07664a; text-underline-offset: 2px; }
@media screen and (max-width: 640px) {
    main { margin: 0; padding: 16px; }
    .facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media print {
    :root { font-size: 10pt; background: #fff; }
    main { margin: 0; padding: 0; }
    .section { padding: 10px 0; }
    .indicator, .callout, .budget-utilisation { break-inside: avoid; }
    header { padding-top: 12px; }
    h1 { font-size: 23pt; }
    p { widows: 2; orphans: 2; }
}
"""


def _text(value, placeholder="Unavailable"):
    return escape(str(value).strip(), quote=True) if value is not None and str(value).strip() else placeholder


def _decimal(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return result if result.is_finite() else None


def _percent(value):
    value = _decimal(value)
    return f"{value:,.2f}%" if value is not None and 0 <= value <= 100 else "Unavailable"


def _amount(value):
    value = _decimal(value)
    return f"${value:,.2f}" if value is not None and value >= 0 else "Unavailable"


def _count(value):
    value = _decimal(value)
    return f"{value:,.0f}" if value is not None and value >= 0 and value == value.to_integral_value() else "Unavailable"


def _number(value):
    value = _decimal(value)
    if value is None:
        return "Unavailable"
    return f"{value:,.0f}" if value == value.to_integral_value() else f"{value:,.8f}".rstrip("0").rstrip(".")


def _facts(items):
    return '<dl class="facts">' + "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in items) + "</dl>"


def _section(title, body):
    return f'<section class="section"><h2>{title}</h2>{body}</section>'


def _missing(message):
    return f'<p class="unavailable">{message}</p>'


def _table(columns, rows):
    heads = "".join(f'<th scope="col">{column}</th>' for column in columns)
    body = "".join("<tr>" + "".join(f"<td>{value}</td>" for value in row) + "</tr>" for row in rows)
    return f'<table class="number"><thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table>'


def _source(context, period=None):
    raw_title = context.get("source")
    raw_url = context.get("source_url")
    if isinstance(raw_title, Mapping):
        raw_url = raw_title.get("url") or raw_title.get("source") or raw_url
        raw_title = raw_title.get("title") or raw_title.get("name")
    title = _text(raw_title)
    if isinstance(raw_url, str):
        try:
            url = urlsplit(raw_url)
        except ValueError:
            url = None
        if url and url.scheme == "https" and url.hostname and not url.username and not url.password:
            title = f'<a href="{_text(raw_url)}">{title}</a>'
    timing = f" · Reporting period {_text(period)}" if period is not None else ""
    return f'<p class="note">Source · {title}{timing}</p>'


def _market(market):
    if not market or not market.get("name"):
        return _missing("No market selected. Select a market to include its available survey estimates.")
    year = market.get("survey_year")
    has_provenance = bool(market.get("source")) and year is not None
    account = _decimal(market.get("fi_account_pct")) if has_provenance else None
    mobile = market.get("mobile_money_pct") if has_provenance else None
    gap = 100 - account if account is not None and 0 <= account <= 100 else None
    contents = _facts((
        ("Selected market", _text(market.get("name"))),
        ("Survey year", _text(year)),
        ("Survey population", "Adults aged 15 and above"),
        ("Financial institution account ownership", _percent(account)),
        ("Financial institution access gap", _percent(gap)),
        ("Mobile money account ownership", _percent(mobile)),
    ))
    return (
        '<p class="profile">National survey evidence</p>'
        + contents
        + '<p class="note">The access gap is 100% minus financial institution account ownership. '
        "Adults without a financial institution account may have a mobile money account. Survey estimates describe "
        "the national adult population.</p>"
        + (f'<p class="note">Financial institution indicator · {_text(market["indicator_definition"])}</p>'
           if market.get("indicator_definition") else "")
        + (f'<p class="note">Mobile money indicator · {_text(market["mobile_money_definition"])}</p>'
           if market.get("mobile_money_definition") else "")
        + _source(market)
    )


def _historical(market):
    history = market.get("historical") if market else None
    if not history or not history.get("source") or not history.get("period"):
        return _missing("No historical financing evidence is available for the current market and period.")
    return (
        '<p class="profile">Observed historical financing evidence</p>'
        + _facts((
            ("Screened historical records", _count(history.get("records"))),
            ("Recorded positive shortfall (USD)", _amount(history.get("shortfall_usd"))),
            ("Recorded funding (USD)", _amount(history.get("funded_usd"))),
        ))
        + _source(history, history["period"])
        + '<p class="note">Crowdfunding figures reflect posted records and stated purposes during the selected period. '
        "They provide no estimate of present demand or future borrower performance.</p>"
    )


def _public_portfolio(history):
    if not history or not history.get("source") or not history.get("period"):
        return _missing("Historical financing evidence is unavailable for public reporting.")
    cohort = history.get("cohort")
    fields = (
        ("Records in the source portfolio", "total_records", _count),
        ("Records in the reported cohort" if cohort else "Historical portfolio records", "records", _count),
        ("Recorded requested amounts (USD)", "requested_usd", _amount),
        ("Recorded funded amounts (USD)", "funded_usd", _amount),
        ("Recorded positive shortfall (USD)", "shortfall_usd", _amount),
        ("Records screened as direct candidates", "direct_records", _count),
    )
    return (
        '<p class="profile">Approved historical portfolio aggregate</p>'
        + (f'<p class="note">Reporting cohort · {_text(cohort)}</p>' if cohort else "")
        + _facts((label, format_value(history.get(key))) for label, key, format_value in fields if key in history)
        + _source(history, history["period"])
        + '<p class="note">This portfolio aggregate is separate from the selected country and the national survey. '
        'The brief uses no country join. Recorded crowdfunding amounts describe historical platform activity.</p>'
    )


def _screening(screening, profile):
    if not screening or not screening.get("description"):
        return _missing("No current assessment. Submit a financing purpose and verify the supporting evidence.")
    if profile == "public":
        mode = "Fictional example · rule evidence and human review"
    elif screening["basis"] == "fictional_example":
        mode = "Fictional example · preliminary research assessment"
    else:
        mode = "Session assessment · preliminary"
    submitted = screening["description"]
    description = _text(submitted)
    outcome = "Human review required" if profile == "public" else _text(screening.get("result"))
    evidence = screening.get("evidence") or ()
    evidence_rows = []
    for item in evidence:
        excerpt = item.get("clause") or item.get("phrase")
        if not excerpt or excerpt not in submitted:
            raise ValueError("Supporting evidence does not match the current financing description.")
        evidence_rows.append((_text(excerpt), _text(item.get("target")), _text(item.get("status"))))
    evidence_html = (
        _table(("Submitted excerpt", "Potential SDG link", "Evidence status"), evidence_rows)
        if evidence_rows else _missing("No narrow supporting excerpt is available.")
    )
    return (
        f'<p class="profile">{mode}</p>'
        f'<h3>Proposed use of proceeds</h3><p class="user-text">{description}</p>'
        + _facts((("Preliminary assessment", outcome), ("Potential SDG alignment", _text(screening.get("alignment")))))
        + f"<h3>Supporting evidence</h3>{evidence_html}"
        + "<h3>Human verification requirements</h3>"
        + f'<p class="callout">{_text(screening.get("verification"), "Verify the stated activity, supporting evidence and attributable spend.")}</p>'
        + '<p class="note">The financing purpose is a separate assessment from the national survey and historical '
        "financing evidence. Clean energy alone primarily relates to SDG 7. SDG 12 requires its own supported mechanism.</p>"
    )


def _allocation(scenario, profile):
    if not scenario:
        return _missing("No allocation scenario selected. Compare strategies and choose a scenario to include.")
    budget = _decimal(scenario.get("budget_usd"))
    allocated = _decimal(scenario.get("allocated_usd"))
    unspent = _decimal(scenario.get("unspent_usd"))
    if any(value is not None and value < 0 for value in (budget, allocated, unspent)):
        raise ValueError("Allocation budgets, spend and remaining amounts must be non-negative.")
    precision = Decimal("0.005")
    if budget is not None and any(value is not None and value - budget >= precision for value in (allocated, unspent)):
        raise ValueError("Allocated and remaining amounts cannot exceed the budget.")
    if None not in (budget, allocated, unspent) and abs(budget - allocated - unspent) >= precision:
        raise ValueError("The allocated and unspent amounts must reconcile to the budget.")
    if not scenario.get("source") or (profile == "research" and not scenario.get("period")):
        return _missing("The scenario has no usable source or reporting period. Refresh the allocation selection.")
    basis = "Synthetic inputs · hypothetical financing" if profile == "public" else "Historical crowdfunding replay · hypothetical financing"
    concentration = scenario.get("concentration") or ()
    rows = [
        (_text(item.get("label")), _amount(item.get("allocated_usd")), _percent(item.get("share_pct")))
        for item in concentration
    ]
    utilisation = ""
    if budget is not None and allocated is not None and budget > 0 and 0 <= allocated <= budget:
        used = 100 * allocated / budget
        utilisation = (
            f'<p class="budget-utilisation"><meter aria-label="Budget utilisation" min="0" max="100" '
            f'value="{used:.6f}">{used:.1f}%</meter> {_percent(used)} of the hypothetical budget allocated</p>'
        )
    return (
        f'<p class="profile">{basis}</p>'
        + _facts((
            ("Selected scenario markets", _text(scenario.get("market"))),
            ("Selected strategy", _text(scenario.get("strategy"))),
            ("Hypothetical budget (USD)", _amount(budget)),
            ("Complete gaps covered", _count(scenario.get("complete_gaps"))),
            ("Hypothetical capital allocated (USD)", _amount(allocated)),
            ("Unspent budget (USD)", _amount(unspent)),
        ))
        + utilisation
        + "<h3>Geographic or category concentration</h3>"
        + (_table(("Group", "Hypothetical allocation (USD)", "Share of allocated budget"), rows)
           if rows else _missing("No concentration is available for this scenario."))
        + _source(scenario, scenario.get("period"))
        + '<p class="note">Scenario outputs illustrate budget trade-offs. They provide no lending decision or commitment.</p>'
    )


def _indicators(monitoring):
    if not monitoring:
        return _missing("No proposed monitoring indicator selected. Establish a baseline and a verification owner before setting a target.")
    parts = ['<p class="profile">Proposed targets · monitoring plan</p>']
    for row in monitoring:
        if row.get("status") != "proposed":
            raise ValueError("Monitoring data in this brief must be proposed.")
        baseline = _decimal(row.get("baseline"))
        target = _decimal(row.get("proposed_target"))
        difference = target - baseline if baseline is not None and target is not None else None
        difference_unit = _text(row.get("difference_unit") or row.get("unit"))
        change = f"{_number(difference)} {difference_unit}" if difference is not None else "Unavailable"
        heading = f'{_text(row.get("indicator"))} · SDG {_text(row.get("target"))}'
        parts.append(
            f'<article class="indicator"><h3>{heading}</h3><p>{_text(row.get("definition"))}</p>'
            + _facts((
                ("Unit", _text(row.get("unit"))),
                ("Planning baseline", _number(baseline)),
                ("Proposed target", _number(target)),
                ("Target minus baseline", change),
                ("Reporting period", _text(row.get("reporting_period"))),
                ("Responsible party", _text(row.get("responsible_party"))),
            ))
            + f'<p><strong>Verification evidence</strong> · {_text(row.get("verification_evidence"))}</p>'
            + f'<p class="note"><strong>Measurement limitations</strong> · {_text(row.get("limitations"))}</p></article>'
        )
    parts.append('<p class="note">Entered values are planning inputs. Targets and differences represent proposed changes.</p>')
    return "".join(parts)


def _next_action(market, screening, scenario, monitoring):
    if not market:
        return "Select a market and check coverage before using national estimates in a research discussion."
    if not screening:
        return "Screen a stated use of proceeds and request evidence for the activity and attributable spend."
    if not scenario:
        return "Compare allocation strategies for the selected planning budget, then document why one scenario is relevant."
    if not monitoring:
        return "Agree a monitoring indicator, baseline, proposed target and verification owner."
    return "Review the research assumptions, verify the stated activity and agree the evidence owner before any financing decision."


def _summary(profile, objective, market, screening, scenario, monitoring, action):
    lines = []
    if objective and str(objective).strip():
        lines.append(f"Objective · {_text(objective)}.")
    if market and market.get("name"):
        coverage = _percent(market.get("fi_account_pct")) if market.get("source") and market.get("survey_year") else "Unavailable"
        lines.append(f"Market · {_text(market['name'])}. Financial institution account ownership · {coverage}.")
    if screening:
        outcome = "Human review required" if profile == "public" else _text(screening.get("result"))
        lines.append(f"Preliminary use-of-proceeds assessment · {outcome}.")
    if scenario and scenario.get("source") and (profile == "public" or scenario.get("period")):
        lines.append(f"Hypothetical allocation · {_count(scenario.get('complete_gaps'))} complete gaps, {_amount(scenario.get('allocated_usd'))} allocated and {_amount(scenario.get('unspent_usd'))} unspent.")
    for row in monitoring:
        lines.append(f"Proposed monitoring · {_text(row.get('indicator'))} · {_number(row.get('proposed_target'))} {_text(row.get('unit'))} · {_text(row.get('reporting_period'))}.")
    lines.append(f"Next action · {action}")
    return '<ul class="brief-summary">' + "".join(f"<li>{line}</li>" for line in lines) + "</ul>"


def render_brief(
    profile, *, objective="", market=None, screening=None, scenario=None,
    monitoring=(), versions=None, generated_on=None, portfolio_evidence=None,
):
    """Return printable HTML; request data stays in memory and all display fields are escaped.

    Market context may carry research-only aggregate history. A public screening
    payload must use the fictional_example basis, and a public scenario must use
    synthetic inputs. An optional public portfolio aggregate has no country link.
    The app supplies these values from its current state.
    """
    if profile not in _PROFILES:
        raise ValueError("Choose the research or public brief profile.")
    screen_bases = {"fictional_example"} if profile == "public" else {"research_session", "fictional_example"}
    scenario_basis = "synthetic" if profile == "public" else "historical_replay"
    if profile == "public" and market and market.get("historical"):
        raise ValueError("Historical financing data are outside the public brief profile.")
    if portfolio_evidence and (
        profile != "public" or portfolio_evidence.get("basis") != "public_portfolio_aggregate"
    ):
        raise ValueError("Only independently approved portfolio aggregates belong in the public evidence section.")
    if screening and screening.get("basis") not in screen_bases:
        raise ValueError("The screening evidence does not match the brief profile.")
    if scenario and scenario.get("basis") != scenario_basis:
        raise ValueError("The allocation inputs do not match the brief profile.")

    if generated_on is None:
        generated_on = datetime.now(_WAT).date()
    elif isinstance(generated_on, datetime):
        generated_on = generated_on.astimezone(_WAT).date() if generated_on.tzinfo else generated_on.date()
    if not isinstance(generated_on, date):
        raise ValueError("Supply a calendar date for brief generation.")

    version_facts = _facts(tuple((_text(label), _text(value)) for label, value in (versions or {}).items()))
    configuration = (
        "Public screening configuration: Rule-based evidence assessment with human review. The fitted ML model is excluded from the public edition."
        if profile == "public" else "Research screening combines frozen rule signals and the fitted model when the artifact is available."
    )
    governance = (
        "<p><strong>Data traceability.</strong> Sections identify the source, reporting period and evidence type where available.</p>"
        f"<p><strong>Preliminary screening.</strong> {configuration} An officer verifies the actual use of proceeds and supporting records.</p>"
        "<p><strong>Controlled scenarios.</strong> Allocation compares strategies under a hypothetical budget. Monitoring values are proposed planning inputs.</p>"
        "<p><strong>Independent evaluation.</strong> Independent human validation is pending. Reviewing a financing purpose is a separate control.</p>"
        "<p><strong>Software verification.</strong> Regression and workflow tests check software behaviour. These checks provide no independent model-performance evidence.</p>"
        "<p><strong>Decision boundaries.</strong> This brief supports institutional research and review. It confers no sustainability certification, credit approval or investment recommendation.</p>"
    )
    history = (
        _section("Published portfolio-level historical context", _public_portfolio(portfolio_evidence))
        if profile == "public"
        else _section("Historical financing evidence", _historical(market))
    )
    action = _next_action(market, screening, scenario, monitoring)
    body = (
        _section("Executive summary", _summary(profile, objective, market, screening, scenario, monitoring, action))
        + _section("Research objective", f'<p class="user-text">{_text(objective, "No research objective recorded.")}</p>')
        + _section("Market assessment", _market(market))
        + history
        + _section("Use-of-proceeds assessment", _screening(screening, profile))
        + _section("Capital allocation scenario", _allocation(scenario, profile))
        + _section("Verification and impact monitoring", _indicators(monitoring))
        + _section("Recommended next action", f'<p class="callout">{action}</p>')
        + _section("Evidence Assurance and Governance", governance)
        + _section("Technical Traceability Appendix", version_facts if versions else _missing("Model and analysis versions are unavailable."))
    )
    mark = _MARK.read_text(encoding="utf-8") if _MARK.is_file() else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Institutional Decision Brief · Capital360</title>
<style>{_STYLE}</style>
</head>
<body>
<main data-profile="{profile}">
<header>
<div class="wordmark">{mark}<span>Capital<span class="accent">360</span></span></div>
<p class="eyebrow">Smarter Capital. Sustainable Impact.</p>
<h1>Institutional Decision Brief</h1>
<p>{_SCOPE[profile]}</p>
<div class="meta"><span class="profile">{_PROFILES[profile]}</span>
<span>Research and decision support</span>
<time datetime="{generated_on.isoformat()}">{generated_on.isoformat()} WAT</time></div>
</header>
{body}
<footer>Capital360 · Keep this brief with its evidence and verification record.</footer>
</main>
</body>
</html>"""
