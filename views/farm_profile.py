"""Bilingual Streamlit interface for local farm profile management."""
from __future__ import annotations

from decimal import Decimal
from contextlib import nullcontext
from hashlib import sha256
from html import escape
import logging

import streamlit as st

import config
from models.farm_profile import ProfileValidationError, validate_profile_input
from storage.farm_repository import FarmRepository
from ui.translations import canonical_language, crop_label, district_label, t
from ui.voice_input import apply_pending_voice_fills, render_field_mic

logger = logging.getLogger("kisan_ai.farm_profile")

_FORM_KEYS = ("farm_name", "district_id", "acreage", "location_mode", "latitude", "longitude",
              "previous_crop", "previous_crop_other", "next_season", "irrigation_access",
              "soil_texture", "soil_ph", "seasonal_budget_pkr")
_FORM_SELECT_FIELDS = (
    "farm_form_district_id", "farm_form_location_mode", "farm_form_previous_crop",
    "farm_form_next_season", "farm_form_irrigation_access", "farm_form_soil_texture",
)


def _defaults(profile=None) -> dict[str, object]:
    if profile is None:
        return {"farm_name": "", "district_id": "", "acreage": "",
                "location_mode": "district_default", "latitude": "", "longitude": "",
                "previous_crop": "unknown", "previous_crop_other": "", "next_season": "rabi",
                "irrigation_access": "unknown", "soil_texture": "unknown", "soil_ph": "",
                "seasonal_budget_pkr": ""}
    return {"farm_name": profile.farm_name, "district_id": profile.district_id,
            "acreage": str(profile.acreage), "location_mode": profile.location_mode,
            "latitude": "" if profile.latitude is None else str(profile.latitude),
            "longitude": "" if profile.longitude is None else str(profile.longitude),
            "previous_crop": profile.previous_crop, "previous_crop_other": profile.previous_crop_other or "",
            "next_season": profile.next_season, "irrigation_access": profile.irrigation_access,
            "soil_texture": profile.soil_texture, "soil_ph": "" if profile.soil_ph is None else str(profile.soil_ph),
            "seasonal_budget_pkr": str(profile.seasonal_budget_pkr)}


def _load_form(profile=None, mode: str = "create") -> None:
    defaults = _defaults(profile)
    select_fields = {field.removeprefix("farm_form_") for field in _FORM_SELECT_FIELDS}
    for key, value in defaults.items():
        if key in select_fields:
            st.session_state[f"_farm_form_{key}"] = value
            st.session_state.pop(f"farm_form_{key}", None)
        else:
            st.session_state[f"farm_form_{key}"] = value
    st.session_state.farm_form_baseline = defaults
    st.session_state["farm_form_mode"] = mode
    st.session_state["farm_edit_id"] = profile.id if profile else None
    st.session_state.pop("farm_form_errors", None)
    for field in _FORM_SELECT_FIELDS:
        st.session_state.pop(f"{field}_urdu", None)
        st.session_state.pop(f"{field}_punjabi", None)


def _schedule_form(profile=None, mode: str = "create") -> None:
    st.session_state.farm_pending_form = (profile, mode)


def _form_value(key: str, default=""):
    if f"farm_form_{key}" in _FORM_SELECT_FIELDS:
        return st.session_state.get(f"_farm_form_{key}", default)
    return st.session_state.get(f"farm_form_{key}", default)


def _draft_is_dirty() -> bool:
    baseline = st.session_state.get("farm_form_baseline", {})
    return any(str(_form_value(key)) != str(value) for key, value in baseline.items())


def _draft() -> dict[str, object]:
    def dec(key: str):
        value = st.session_state.get(f"farm_form_{key}", "")
        return None if str(value).strip() == "" else value
    mode = _form_value("location_mode", "district_default")
    return {
        "farm_name": st.session_state.get("farm_form_farm_name", ""),
        "district_id": _form_value("district_id"),
        "acreage": dec("acreage"),
        "previous_crop": _form_value("previous_crop"),
        "previous_crop_other": st.session_state.get("farm_form_previous_crop_other", ""),
        "next_season": _form_value("next_season"),
        "irrigation_access": _form_value("irrigation_access"),
        "soil_texture": _form_value("soil_texture"),
        "seasonal_budget_pkr": st.session_state.get("farm_form_seasonal_budget_pkr", ""),
        "location_mode": mode,
        "latitude": dec("latitude") if mode == "custom_coordinates" else None,
        "longitude": dec("longitude") if mode == "custom_coordinates" else None,
        "soil_ph": dec("soil_ph"),
    }


def _prepare_selectbox_language(language: str) -> dict[str, str]:
    """Give translated option labels fresh widget identities while keeping stable values."""
    previous_language = st.session_state.get("farm_form_widget_language")
    keys: dict[str, str] = {}
    for field in _FORM_SELECT_FIELDS:
        form_field = field.removeprefix("farm_form_")
        canonical_key = f"_farm_form_{form_field}"
        lang_id = canonical_language(language)
        widget_key = field if lang_id == "en" else f"{field}_{'urdu' if lang_id == 'ur' else 'punjabi'}"
        if previous_language != language or widget_key not in st.session_state:
            st.session_state[widget_key] = st.session_state.get(canonical_key)
        keys[field] = widget_key
    st.session_state.farm_form_widget_language = language
    return keys


def _profile_summary(profile, active_id: str | None, language: str) -> str:
    active = f" · {t(language, 'farm_active')}" if profile.id == active_id else ""
    return f"{profile.farm_name} — {district_label(profile.district_id, language)} · {profile.acreage:g} {t(language, 'farm_acres')} · {t(language, 'season_' + profile.next_season)}{active} · {profile.id[:8]}"


def render(language: str, repository: FarmRepository | None = None, *, owner_id: str | None = None) -> None:
    repository = repository or FarmRepository(owner_id=owner_id)
    if owner_id is not None and repository.owner_id != owner_id:
        raise PermissionError("Cross-user farm profile view access denied.")
    language_id = canonical_language(language)
    is_urdu = language_id == "ur"
    is_rtl = language_id in {"ur", "pa"}
    if is_rtl:
        font = '"Noto Nastaliq Urdu","Geeza Pro",Tahoma,sans-serif'
        st.markdown('''<style>
        [data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] h4,
        [data-testid="stMain"] label,[data-testid="stMain"] p,[data-testid="stMain"] [data-testid="stAlert"] {
          direction:rtl;text-align:right;font-family:"Noto Nastaliq Urdu","Geeza Pro",Tahoma,sans-serif;
          letter-spacing:normal;line-height:1.85;
        }
        [data-testid="stMain"] h1 {font-size:clamp(2rem,4vw,3.2rem)!important;line-height:1.8!important;}
        [data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] h4 {line-height:1.9!important;}
        [data-testid="stMain"] input {direction:ltr;text-align:left;font-family:system-ui,sans-serif;}
        [data-testid="stMain"] [data-baseweb="select"] {direction:rtl;}
        </style>''', unsafe_allow_html=True)
    st.title(t(language, "farm_title"))
    st.caption(t(language, "farm_desc"))
    try:
        profiles = repository.list_profiles()
        active = repository.get_active_profile()
    except Exception as exc:
        logger.error("Farm profile read failed (%s)", type(exc).__name__)
        st.error(t(language, "farm_db_error"))
        return
    pending_form = st.session_state.pop("farm_pending_form", None)
    if pending_form:
        _load_form(*pending_form)
    pending_selection = st.session_state.pop("farm_pending_selected_id", None)
    selection_was_reset = pending_selection is not None
    if pending_selection:
        st.session_state["farm_selected_id"] = pending_selection
    st.subheader(t(language, "farm_saved"))
    if profiles:
        profile_by_id = {p.id: p for p in profiles}
        if st.session_state.get("farm_selected_id") not in profile_by_id:
            st.session_state.farm_selected_id = active.id if active else profiles[0].id
        profile_ids = list(profile_by_id)
        selected_index = profile_ids.index(st.session_state.farm_selected_id)
        # A changed option set gets a new widget identity. This prevents the
        # browser selectbox from retaining a just-deleted option across reruns.
        selection_widget_key = "farm_selected_" + sha256("|".join(profile_ids).encode()).hexdigest()[:12]
        if selection_was_reset:
            # Seed the replacement widget's own state as well as the canonical
            # selection. The same option set may have existed earlier in this
            # session, so its keyed widget state can otherwise revive a stale
            # selection when Streamlit restores widget values on rerun.
            st.session_state[selection_widget_key] = st.session_state.farm_selected_id
        selected_id = st.selectbox(t(language, "farm_choose"), profile_ids,
                                   index=selected_index, key=selection_widget_key,
                                   format_func=lambda pid: _profile_summary(profile_by_id[pid], active.id if active else None, language))
        st.session_state.farm_selected_id = selected_id
        selected = profile_by_id[selected_id]
        st.markdown(f"**{t(language, 'farm_name_label')}:** {escape(selected.farm_name)}")
        a, b, c = st.columns(3)
        if selected.id == (active.id if active else None):
            a.info(t(language, "farm_is_active"))
        elif a.button(t(language, "farm_set_active"), key="farm_set_active"):
            try:
                repository.set_active_profile(selected.id)
                st.success(t(language, "farm_active_changed"))
                st.rerun()
            except Exception as exc:
                logger.error("Active farm update failed (%s)", type(exc).__name__)
                st.error(t(language, "farm_db_error"))
        if b.button(t(language, "farm_edit"), key="farm_edit"):
            if _draft_is_dirty():
                st.session_state.farm_replace_draft_pending = selected.id
            else:
                _load_form(selected, "edit")
            st.rerun()
        if c.button(t(language, "farm_new"), key="farm_new"):
            if _draft_is_dirty():
                st.session_state.farm_replace_draft_pending = "__new__"
            else:
                _load_form(None, "create")
            st.rerun()
        if st.button(t(language, "farm_delete"), key="farm_delete"):
            st.session_state.farm_delete_pending = selected.id
        pending = st.session_state.get("farm_delete_pending")
        if pending == selected.id:
            st.warning(t(language, "farm_delete_confirm").format(name=selected.farm_name))
            yes, no = st.columns(2)
            if yes.button(t(language, "farm_confirm_delete"), key="farm_confirm_delete"):
                try:
                    deleted = repository.delete_profile(selected.id)
                    if not deleted:
                        raise RuntimeError("Selected farm was no longer present.")
                    st.session_state.pop("farm_delete_pending", None)
                    if st.session_state.get("farm_edit_id") == selected.id:
                        _load_form(None)
                    # Select a row that exists in the post-delete repository snapshot.
                    # Keeping the deleted selectbox key across Streamlit's rerun can
                    # briefly render its stale label when the active farm was removed.
                    remaining = repository.list_profiles()
                    active_after_delete = repository.get_active_profile()
                    next_selected = (active_after_delete.id if active_after_delete else
                                     remaining[0].id if remaining else None)
                    if next_selected:
                        st.session_state.farm_pending_selected_id = next_selected
                    st.success(t(language, "farm_deleted"))
                    st.rerun()
                except Exception as exc:
                    logger.error("Farm deletion failed (%s)", type(exc).__name__)
                    st.error(t(language, "farm_db_error"))
            if no.button(t(language, "farm_cancel_delete"), key="farm_cancel_delete"):
                st.session_state.pop("farm_delete_pending", None)
                st.rerun()
        replace_pending = st.session_state.get("farm_replace_draft_pending")
        if replace_pending:
            replacement = profile_by_id.get(replace_pending) if replace_pending != "__new__" else None
            if replacement or replace_pending == "__new__":
                replace_name = replacement.farm_name if replacement else t(language, "farm_new_label")
                st.warning(t(language, "farm_draft_discard_warning").format(name=replace_name))
                use, keep = st.columns(2)
                if use.button(t(language, "farm_discard_draft"), key="farm_discard_draft"):
                    st.session_state.pop("farm_replace_draft_pending", None)
                    _load_form(replacement, "edit" if replacement else "create")
                    st.rerun()
                if keep.button(t(language, "farm_keep_draft"), key="farm_keep_draft"):
                    st.session_state.pop("farm_replace_draft_pending", None)
                    st.rerun()
    else:
        st.info(t(language, "farm_empty"))
        if st.button(t(language, "farm_new"), key="farm_new_empty"):
            _load_form(None, "create")
            st.rerun()

    if "farm_form_mode" not in st.session_state:
        _load_form(None)
    mode = st.session_state.farm_form_mode
    current_edit_id = st.session_state.get("farm_edit_id")
    select_keys = _prepare_selectbox_language(language)
    apply_pending_voice_fills()
    st.subheader(t(language, "farm_update_heading") if mode == "edit" else t(language, "farm_create_heading"))
    if mode == "edit":
        editing_profile = next((profile for profile in profiles if profile.id == current_edit_id), None)
        if editing_profile:
            st.info(t(language, "farm_editing_profile").format(name=editing_profile.farm_name, short_id=editing_profile.id[:8]))
            if st.session_state.get("farm_selected_id") != current_edit_id:
                selected_name = next((p.farm_name for p in profiles if p.id == st.session_state.get("farm_selected_id")), "")
                st.warning(t(language, "farm_draft_preserved").format(name=editing_profile.farm_name, selected=selected_name))
        else:
            st.warning(t(language, "farm_missing"))
    # Individual widgets rerun normally, keeping drafts synchronized when language changes.
    with nullcontext():
        hdr_l, hdr_r = st.columns([6, 1])
        hdr_l.markdown(f"#### {t(language, 'farm_general')}")
        render_field_mic(
            "farm_all_fields",
            "farm_form_farm_name",
            language,
            multi_fill=True,
            select_key_map={
                "district_id": select_keys["farm_form_district_id"],
                "previous_crop": select_keys["farm_form_previous_crop"],
                "next_season": select_keys["farm_form_next_season"],
                "irrigation_access": select_keys["farm_form_irrigation_access"],
                "soil_texture": select_keys["farm_form_soil_texture"],
            },
            help_text="Speak one sentence to fill multiple blanks at once",
            container=hdr_r,
        )
        fn_l, fn_r = st.columns([9, 1])
        fn_l.text_input(t(language, "farm_name_label"), key="farm_form_farm_name", max_chars=80)
        render_field_mic("farm_name", "farm_form_farm_name", language, help_text="Speak farm name", container=fn_r)

        dt_l, dt_r = st.columns([9, 1])
        district_value = dt_l.selectbox(t(language, "farm_district"), ("", *tuple(config.PILOT_DISTRICTS)),
                                      key=select_keys["farm_form_district_id"],
                                      format_func=lambda did: district_label(did, language) if did else t(language, "farm_choose_district"))
        render_field_mic("district_id", select_keys["farm_form_district_id"], language, raw_key="_farm_form_district_id", help_text="Speak district", container=dt_r)
        st.session_state["_farm_form_district_id"] = district_value

        ac_l, ac_r = st.columns([9, 1])
        ac_l.text_input(t(language, "farm_acreage"), key="farm_form_acreage", help=t(language, "farm_acreage_help"))
        render_field_mic("acreage", "farm_form_acreage", language, help_text="Speak acreage or kanal", container=ac_r)

        location_value = st.selectbox(t(language, "farm_location_mode"), ("district_default", "custom_coordinates"),
                                      key=select_keys["farm_form_location_mode"],
                                      format_func=lambda value: t(language, "location_" + value))
        st.session_state["_farm_form_location_mode"] = location_value
        st.caption(t(language, "farm_location_help"))
        if _form_value("location_mode") == "custom_coordinates":
            left, right = st.columns(2)
            left.text_input(t(language, "farm_latitude"), key="farm_form_latitude")
            right.text_input(t(language, "farm_longitude"), key="farm_form_longitude")
            st.caption(t(language, "farm_location_warning"))
        st.markdown(f"#### {t(language, 'farm_agriculture')}")
        cp_l, cp_r = st.columns([9, 1])
        crop_value = cp_l.selectbox(t(language, "farm_previous_crop"), tuple(config.CROP_OPTIONS),
                                  key=select_keys["farm_form_previous_crop"],
                                  format_func=lambda crop: crop_label(crop, language))
        render_field_mic("previous_crop", select_keys["farm_form_previous_crop"], language, raw_key="_farm_form_previous_crop", help_text="Speak previous crop", container=cp_r)
        st.session_state["_farm_form_previous_crop"] = crop_value
        if _form_value("previous_crop") == "other":
            st.text_input(t(language, "farm_other_crop"), max_chars=100, key="farm_form_previous_crop_other")
        col1, col1_m, col2, col2_m = st.columns([5, 1, 5, 1])
        season_value = col1.selectbox(t(language, "farm_next_season"), ("", "rabi", "kharif"),
                                      key=select_keys["farm_form_next_season"],
                                      format_func=lambda value: t(language, "season_" + value) if value else t(language, "farm_choose_season"))
        render_field_mic("next_season", select_keys["farm_form_next_season"], language, raw_key="_farm_form_next_season", help_text="Speak Rabi or Kharif", container=col1_m)
        irrigation_value = col2.selectbox(t(language, "farm_irrigation"), ("rainfed", "limited", "reliable", "unknown"),
                                         key=select_keys["farm_form_irrigation_access"],
                                         format_func=lambda value: t(language, "irrigation_" + value))
        render_field_mic("irrigation_access", select_keys["farm_form_irrigation_access"], language, raw_key="_farm_form_irrigation_access", help_text="Speak irrigation access", container=col2_m)
        sl_l, sl_r = st.columns([9, 1])
        soil_value = sl_l.selectbox(t(language, "farm_soil"), ("sandy", "loamy", "clayey", "unknown"),
                                  key=select_keys["farm_form_soil_texture"],
                                  format_func=lambda value: t(language, "soil_" + value))
        render_field_mic("soil_texture", select_keys["farm_form_soil_texture"], language, raw_key="_farm_form_soil_texture", help_text="Speak soil type", container=sl_r)
        st.session_state["_farm_form_next_season"] = season_value
        st.session_state["_farm_form_irrigation_access"] = irrigation_value
        st.session_state["_farm_form_soil_texture"] = soil_value
        st.markdown(f"#### {t(language, 'farm_budget_soil')}")
        st.caption(t(language, "farm_budget_help"))
        left, left_m, right, right_m = st.columns([5, 1, 5, 1])
        left.text_input(t(language, "farm_budget"), key="farm_form_seasonal_budget_pkr")
        render_field_mic("seasonal_budget_pkr", "farm_form_seasonal_budget_pkr", language, help_text="Speak budget in PKR", container=left_m)
        right.text_input(t(language, "farm_ph"), key="farm_form_soil_ph", help=t(language, "farm_ph_help"))
        render_field_mic("soil_ph", "farm_form_soil_ph", language, help_text="Speak soil pH", container=right_m)
        submit_label = t(language, "farm_update") if mode == "edit" else t(language, "farm_save")
        submitted = st.button(submit_label, key="farm_submit", type="primary")
    if st.button(t(language, "farm_cancel_edit"), key="farm_cancel_edit"):
        _schedule_form(None)
        st.rerun()
    if submitted:
        try:
            validated = validate_profile_input(_draft())
            if mode == "edit" and current_edit_id:
                saved = repository.update_profile(current_edit_id, validated)
                if saved is None:
                    st.error(t(language, "farm_missing"))
                    return
                st.success(t(language, "farm_updated"))
                _schedule_form(saved, "edit")
            else:
                saved = repository.create_profile(validated)
                st.success(t(language, "farm_saved_success"))
                st.session_state.farm_pending_selected_id = saved.id
                _schedule_form(saved, "edit")
            st.rerun()
        except ProfileValidationError as exc:
            st.session_state.farm_form_errors = exc.errors
        except Exception as exc:
            logger.error("Farm profile save failed (%s)", type(exc).__name__)
            st.error(t(language, "farm_db_error"))
    for field, message in st.session_state.get("farm_form_errors", {}).items():
        st.error(t(language, "field_" + field) + ": " + t(language, "validation_" + field, fallback=message))
    try:
        raw_budget = st.session_state.get("farm_form_seasonal_budget_pkr", "")
        raw_acreage = st.session_state.get("farm_form_acreage", "")
        if str(raw_budget).strip() and str(raw_acreage).strip():
            budget = Decimal(str(raw_budget)); acreage = Decimal(str(raw_acreage))
            if budget.is_finite() and acreage.is_finite() and acreage > 0 and budget >= 0 and budget == budget.to_integral_value():
                st.caption(t(language, "farm_budget_per_acre").format(value=f"{budget / acreage:,.2f}"))
    except Exception:
        pass
