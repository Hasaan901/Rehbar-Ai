import streamlit as st
from ui.translations import canonical_language, t
from views.knowledge_library import render_knowledge_library
PAGES = {"climate":("climate_title","climate_desc","🌦️"),"rotation":("rotation_title","rotation_desc","🌾"),"assistant":("assistant_title","assistant_desc","💬"),"dashboard":("dashboard_title","dashboard_desc","📋")}
def render(page: str, language: str) -> None:
    title,description,icon = PAGES[page]
    lang_id = canonical_language(language)
    st.markdown(f'<div dir="{"rtl" if lang_id in {"ur", "pa"} else "ltr"}"><div class="eyebrow">{t(language,"planned")}</div><section class="placeholder-card"><div class="feature-icon">{icon}</div><h2>{t(language,title)}</h2><p>{t(language,description)}</p><span class="tag">{t(language,"planned_status")}</span></section><p class="note">{t(language,"go_back")}</p></div>',unsafe_allow_html=True)
    if page == "rotation":
        render_knowledge_library(language)
