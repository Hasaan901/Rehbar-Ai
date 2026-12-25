"""Reusable Refined Agri-Tech Editorial interface components."""
from html import escape
import streamlit as st


def page_header(eyebrow: str, title: str, description: str) -> None:
    st.markdown(
        f'<div class="rh-section-kicker">{escape(eyebrow)}</div>'
        f'<h1>{escape(title)}</h1>'
        f'<p class="lead">{escape(description)}</p>',
        unsafe_allow_html=True,
    )


def status_pill(label: str, healthy: bool) -> None:
    state_cls = "ready" if healthy else "not-ready"
    state_text = "● Ready" if healthy else "○ Unavailable"
    st.markdown(
        f'<div class="status-row"><span>{escape(label)}</span>'
        f'<span class="pill {state_cls}">{state_text}</span></div>',
        unsafe_allow_html=True,
    )


def editorial_banner(kicker: str, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="rh-page-banner">'
        f'<div class="rh-banner-kicker">{escape(kicker)}</div>'
        f'<h2>{escape(title)}</h2>'
        f'<p>{escape(subtitle)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )
