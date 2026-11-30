"""Presentation primitives for the Capital360 Streamlit workspaces."""

from base64 import b64encode
from html import escape
from math import isfinite
from pathlib import Path

import streamlit as st


NAVY = "#0C1E2B"
MINT = "#5DE4AD"
GREEN = "#087F5B"
MUTED = "#4C6072"
WHITE = "#FFFFFF"
ASSETS = Path(__file__).resolve().parent / "assets"
BRAND_MARK = ASSETS / "capital360-mark.svg"
PAGES = {
    "Executive Intelligence": ":material/space_dashboard:",
    "Market Intelligence": ":material/public:",
    "Sustainable Finance": ":material/fact_check:",
    "Capital Allocation": ":material/account_balance:",
    "Model Governance": ":material/verified_user:",
}


def setup():
    st.set_page_config(
        page_title="Capital360 | Financial Intelligence",
        page_icon=str(BRAND_MARK) if BRAND_MARK.is_file() else ":material/monitoring:",
        layout="wide",
        initial_sidebar_state=232,
    )
    st.html(ASSETS / "institutional.css")


def brand(edition=None, evidence_status=None):
    mark = ""
    if BRAND_MARK.is_file():
        encoded = b64encode(BRAND_MARK.read_bytes()).decode("ascii")
        mark = f'<img class="c360-logo" alt="" width="37" height="37" src="data:image/svg+xml;base64,{encoded}">'
    identity = '<span class="c360-wordmark">Capital<span>360</span></span>'
    if edition is None:
        st.html(f'<div class="c360-brand c360-brand-rail">{mark}{identity}</div>')
        return
    st.html(
        f'<header class="c360-brand c360-brand-main">{mark}<div>{identity}'
        '<span class="c360-brand-description">Institutional Intelligence Platform</span></div>'
        f'<p class="c360-context">{escape(edition)}<br>{escape(evidence_status or "")}</p></header>'
    )


def sidebar(current_page, navigate):
    with st.sidebar:
        brand()
        st.caption("Smarter Capital. Sustainable Impact.")
        with st.container(key="workspace_navigation"):
            st.markdown("**Workspaces**")
            for page, icon in PAGES.items():
                st.button(
                    page,
                    key=f"nav_{page}",
                    type="primary" if page == current_page else "secondary",
                    icon=icon,
                    width="stretch",
                    on_click=navigate,
                    args=(page,),
                )
        st.divider()
        st.markdown("**Data coverage**")
        st.caption("Kiva · 2014–July 2017  \nGlobal Findex · 2014, 2017 and 2024")
        st.caption(
            "Research prototype. No live lending, individual credit scores or certified green eligibility."
        )
        st.caption(
            "[Kiva](https://www.kaggle.com/datasets/kiva/data-science-for-good-kiva-crowdfunding)"
            " · [World Bank Global Findex](https://www.worldbank.org/en/publication/globalfindex/download-data)"
        )


def page_header(page, description):
    st.html(
        '<nav class="c360-breadcrumb" aria-label="Breadcrumb">'
        '<span>Capital360</span><span class="c360-separator" aria-hidden="true">/</span>'
        f'<span aria-current="page">{escape(page)}</span></nav>'
    )
    st.title(page, anchor=False)
    st.caption(description)


def section(title, description=None):
    st.header(title, anchor=False)
    if description:
        st.caption(description)


def insight(title, body):
    st.html(
        f'<aside class="c360-insight"><strong>{escape(title)}</strong>'
        f'<p>{escape(body)}</p></aside>'
    )


def chart(fig, height=320, *, key=None):
    fig.update_layout(
        template="plotly_white",
        height=height,
        font={"family": "Inter, Segoe UI, sans-serif", "color": NAVY, "size": 12},
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        margin={"l": 12, "r": 18, "t": 22, "b": 16},
        legend_title_text="",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        hoverlabel={"bgcolor": WHITE, "bordercolor": "#C5D3DC", "font_color": NAVY},
        separators=".,",
    )
    fig.update_xaxes(automargin=True, gridcolor="#E6EDF1", zeroline=False)
    fig.update_yaxes(automargin=True, gridcolor="#E6EDF1", zeroline=False)
    st.plotly_chart(
        fig,
        width="stretch",
        theme=None,
        key=key,
        config={"displaylogo": False, "displayModeBar": False, "responsive": True},
    )


def money(value):
    return f"${value:,.0f}" if value is not None and isfinite(value) else "Unavailable"


def percent(fraction, decimals=2):
    return percentage(100 * fraction if fraction is not None else None, decimals)


def percentage(value, decimals=2):
    return f"{value:,.{decimals}f}%" if value is not None and isfinite(value) else "Unavailable"
