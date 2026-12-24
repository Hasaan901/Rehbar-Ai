"""Shared application shell and styling."""
from pathlib import Path
import streamlit as st
CSS_PATH = Path(__file__).resolve().parents[1] / "assets" / "styles.css"
def apply_styles() -> None:
    st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
def configure_page() -> None:
    st.set_page_config(page_title="Rehbar Ai · Farm planning", page_icon="🌱", layout="wide", initial_sidebar_state="expanded")
