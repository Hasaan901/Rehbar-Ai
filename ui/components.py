"""Reusable Refined Agri-Tech Editorial interface components."""
from collections.abc import Callable
from html import escape
import streamlit as st

from ui.translations import canonical_language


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


def render_language_picker(language: str, key: str, *, before_rerun: Callable[[], None] | None = None) -> None:
    options = {"en": "English", "ur": "اردو", "pa": "پنجابی"}
    current = options[canonical_language(language)]
    language_key = f"_{key}_rendered_language"
    if key not in st.session_state or st.session_state.get(language_key) != current:
        st.session_state[key] = current
        st.session_state[language_key] = current
    selected = st.radio(
        {"English": "Language", "اردو": "زبان", "پنجابی": "زبان"}[current],
        tuple(options.values()),
        horizontal=True,
        key=key,
        label_visibility="collapsed",
        width="stretch",
    )
    if selected != current:
        st.session_state["pending_language"] = selected
        if before_rerun is not None:
            before_rerun()
        st.rerun()
