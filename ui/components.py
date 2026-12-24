"""Reusable interface components."""
import streamlit as st
def page_header(eyebrow: str, title: str, description: str) -> None:
    st.markdown(f'<div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p class="lead">{description}</p>', unsafe_allow_html=True)
def status_pill(label: str, healthy: bool) -> None:
    st.markdown(f'<div class="status-row"><span>{label}</span><span class="pill {"ready" if healthy else "not-ready"}">{"● Ready" if healthy else "○ Unavailable"}</span></div>', unsafe_allow_html=True)
