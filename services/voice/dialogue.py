"""Deterministic conversational farm profile agent for voice interaction (M11-D).

Reuses existing Rehbar contracts exclusively:
- ``models.farm_profile.validate_profile_input()``
- ``models.farm_profile.FarmProfileInput``
- ``storage.farm_repository.FarmRepository.create_profile()``
- ``storage.farm_repository.FarmRepository.set_active_profile()``

No direct SQLite queries outside ``FarmRepository``. Never saves without explicit
farmer confirmation and never creates duplicate records on repeated confirmations.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from models.farm_profile import FarmProfile, FarmProfileInput, ProfileValidationError, validate_profile_input
from models.voice import VoiceLanguage
from services.voice.intent import normalize_digits, parse_voice_intent
from services.voice.localization import format_spoken_quantity, get_spoken_prompt
from storage.farm_repository import FarmRepository

DialogueStatus = Literal["collecting", "awaiting_confirmation", "saved", "cancelled"]

_REQUIRED_ORDER: tuple[str, ...] = (
    "farm_name",
    "district_id",
    "acreage",
    "previous_crop",
    "next_season",
    "irrigation_access",
    "soil_texture",
    "seasonal_budget_pkr",
    "soil_ph",
)

_PROMPT_FOR_FIELD: dict[str, str] = {
    "farm_name": "ask_farm_name",
    "district_id": "ask_district",
    "acreage": "ask_acreage",
    "previous_crop": "ask_previous_crop",
    "next_season": "ask_next_season",
    "irrigation_access": "ask_irrigation",
    "soil_texture": "ask_soil_texture",
    "seasonal_budget_pkr": "ask_budget",
    "soil_ph": "ask_soil_ph",
}

_SKIP_WORDS = ("skip", "none", "no", "nahi", "nahin", "نہیں", "نئیں", "پتا نہیں", "معلوم نہیں", "خالی", "چھڈ دیو", "چھوڑ دیں")


@dataclass
class FarmDialogueState:
    """Ephemeral per-owner state for collecting a farm profile via voice."""

    language: VoiceLanguage = "ur"
    status: DialogueStatus = "collecting"
    collected: dict[str, object] = field(default_factory=dict)
    soil_ph_answered: bool = False
    current_field: str | None = "farm_name"
    last_prompt: str = ""
    validation_errors: dict[str, str] = field(default_factory=dict)
    saved_profile_id: str | None = None
    duplicate_write_blocked: bool = False


@dataclass(frozen=True)
class DialogueTurnResult:
    """Response emitted after processing one farmer utterance."""

    status: DialogueStatus
    reply_text: str
    prompt_key: str
    current_field: str | None
    needs_confirmation: bool
    saved_profile: FarmProfile | None = None
    validation_errors: dict[str, str] = field(default_factory=dict)


def start_farm_dialogue(language: VoiceLanguage = "ur") -> tuple[FarmDialogueState, DialogueTurnResult]:
    """Initialize a fresh farm-profile collection session."""
    state = FarmDialogueState(language=language, status="collecting", current_field="farm_name")
    prompt = get_spoken_prompt(language, "ask_farm_name")
    state.last_prompt = prompt
    return state, DialogueTurnResult(
        status="collecting",
        reply_text=prompt,
        prompt_key="ask_farm_name",
        current_field="farm_name",
        needs_confirmation=False,
    )


def _next_missing_field(state: FarmDialogueState) -> str | None:
    for field_name in _REQUIRED_ORDER:
        if field_name == "soil_ph":
            if not state.soil_ph_answered:
                return "soil_ph"
            continue
        if field_name not in state.collected or state.collected[field_name] in (None, ""):
            return field_name
    return None


def _build_confirmation_summary(state: FarmDialogueState) -> str:
    lang = state.language
    c = state.collected
    parts = [
        f"{c.get('farm_name', '')}",
        f"{c.get('district_id', '')}",
        format_spoken_quantity(c.get("acreage", ""), "acres", lang),
        f"{c.get('previous_crop', '')}",
        f"{c.get('next_season', '')}",
        f"{c.get('irrigation_access', '')}",
        f"{c.get('soil_texture', '')}",
        format_spoken_quantity(c.get("seasonal_budget_pkr", 0), "pkr", lang),
    ]
    if c.get("soil_ph") is not None:
        parts.append(f"pH {c['soil_ph']}")
    return "، ".join(str(p) for p in parts if p)


def _validate_collected(state: FarmDialogueState) -> tuple[FarmProfileInput | None, dict[str, str]]:
    payload = {
        "farm_name": str(state.collected.get("farm_name", "")).strip(),
        "district_id": str(state.collected.get("district_id", "")).strip(),
        "acreage": str(state.collected.get("acreage", "")).strip(),
        "previous_crop": str(state.collected.get("previous_crop", "")).strip(),
        "next_season": str(state.collected.get("next_season", "")).strip(),
        "irrigation_access": str(state.collected.get("irrigation_access", "")).strip(),
        "soil_texture": str(state.collected.get("soil_texture", "")).strip(),
        "seasonal_budget_pkr": str(state.collected.get("seasonal_budget_pkr", "")).strip(),
        "soil_ph": "" if state.collected.get("soil_ph") is None else str(state.collected.get("soil_ph")),
        "location_mode": "district_default",
    }
    try:
        validated = validate_profile_input(payload)
        return validated, {}
    except ProfileValidationError as exc:
        return None, dict(exc.errors)


def process_dialogue_turn(
    state: FarmDialogueState,
    utterance: str,
    *,
    owner_id: str,
    db_path: str | Path | None = None,
) -> DialogueTurnResult:
    """Advance the deterministic state machine by one utterance."""
    if not owner_id:
        raise ValueError("owner_id is required for owner-scoped farm profile operations.")

    lang = state.language
    raw = (utterance or "").strip()
    if not raw:
        msg = get_spoken_prompt(lang, "uncertainty")
        return DialogueTurnResult(
            status=state.status,
            reply_text=msg,
            prompt_key="uncertainty",
            current_field=state.current_field,
            needs_confirmation=state.status == "awaiting_confirmation",
        )

    parsed = parse_voice_intent(raw)

    # Allow repeat at any state.
    if parsed.intent == "repeat" and state.last_prompt:
        return DialogueTurnResult(
            status=state.status,
            reply_text=state.last_prompt,
            prompt_key="repeat",
            current_field=state.current_field,
            needs_confirmation=state.status == "awaiting_confirmation",
        )

    # Already saved — never create a duplicate record on repeated confirmations.
    if state.status == "saved":
        state.duplicate_write_blocked = True
        msg = get_spoken_prompt(lang, "profile_saved")
        return DialogueTurnResult(
            status="saved",
            reply_text=msg,
            prompt_key="profile_saved",
            current_field=None,
            needs_confirmation=False,
        )

    # Handle explicit confirmation / cancellation when all fields are ready.
    if state.status == "awaiting_confirmation":
        if parsed.intent == "cancel":
            state.status = "cancelled"
            state.collected.clear()
            state.current_field = None
            msg = get_spoken_prompt(lang, "profile_cancelled")
            state.last_prompt = msg
            return DialogueTurnResult(
                status="cancelled",
                reply_text=msg,
                prompt_key="profile_cancelled",
                current_field=None,
                needs_confirmation=False,
            )
        if parsed.intent == "confirm":
            validated, errors = _validate_collected(state)
            if validated is None or errors:
                state.validation_errors = errors
                state.status = "collecting"
                first_err = next(iter(errors.keys()), "farm_name")
                state.current_field = first_err if first_err in _PROMPT_FOR_FIELD else "farm_name"
                prompt_key = _PROMPT_FOR_FIELD[state.current_field]
                msg = get_spoken_prompt(lang, prompt_key)
                state.last_prompt = msg
                return DialogueTurnResult(
                    status="collecting",
                    reply_text=msg,
                    prompt_key=prompt_key,
                    current_field=state.current_field,
                    needs_confirmation=False,
                    validation_errors=errors,
                )
            repo = FarmRepository(db_path, owner_id=owner_id)
            profile = repo.create_profile(validated)
            repo.set_active_profile(profile.id)
            state.saved_profile_id = profile.id
            state.status = "saved"
            state.current_field = None
            msg = get_spoken_prompt(lang, "profile_saved")
            state.last_prompt = msg
            return DialogueTurnResult(
                status="saved",
                reply_text=msg,
                prompt_key="profile_saved",
                current_field=None,
                needs_confirmation=False,
                saved_profile=profile,
            )
        # Re-prompt confirmation if unclear
        summary = _build_confirmation_summary(state)
        msg = get_spoken_prompt(lang, "confirm_profile", summary=summary)
        state.last_prompt = msg
        return DialogueTurnResult(
            status="awaiting_confirmation",
            reply_text=msg,
            prompt_key="confirm_profile",
            current_field=None,
            needs_confirmation=True,
        )

    # Cancel during collection
    if parsed.intent == "cancel" and state.current_field != "soil_ph":
        state.status = "cancelled"
        state.collected.clear()
        state.current_field = None
        msg = get_spoken_prompt(lang, "profile_cancelled")
        state.last_prompt = msg
        return DialogueTurnResult(
            status="cancelled",
            reply_text=msg,
            prompt_key="profile_cancelled",
            current_field=None,
            needs_confirmation=False,
        )

    # Never silently accept ambiguous critical values.
    if parsed.ambiguous_fields:
        msg = get_spoken_prompt(lang, "uncertainty")
        return DialogueTurnResult(
            status="collecting",
            reply_text=msg,
            prompt_key="uncertainty",
            current_field=state.current_field,
            needs_confirmation=False,
        )

    # Apply any unambiguously parsed structured slots (allows multi-slot answers too).
    for key, val in parsed.slots.items():
        if key in _PROMPT_FOR_FIELD:
            state.collected[key] = val
            if key == "soil_ph":
                state.soil_ph_answered = True

    # Special handling for free-text / direct numeric answers to the currently asked field.
    cur = state.current_field
    if cur == "farm_name" and "farm_name" not in state.collected:
        clean_name = raw.strip()
        if 1 <= len(clean_name) <= 80:
            state.collected["farm_name"] = clean_name
    elif cur == "soil_ph" and not state.soil_ph_answered:
        lowered = raw.lower()
        if any(w in lowered for w in _SKIP_WORDS):
            state.collected["soil_ph"] = None
            state.soil_ph_answered = True
        else:
            norm = normalize_digits(raw).strip()
            try:
                num = float(norm)
                if 0.0 <= num <= 14.0:
                    state.collected["soil_ph"] = str(num)
                    state.soil_ph_answered = True
            except ValueError:
                pass
    elif cur == "seasonal_budget_pkr" and "seasonal_budget_pkr" not in state.collected:
        norm = normalize_digits(raw).strip()
        if norm.isdigit():
            state.collected["seasonal_budget_pkr"] = int(norm)
    elif cur == "acreage" and "acreage" not in state.collected:
        norm = normalize_digits(raw).strip()
        try:
            if float(norm) > 0:
                state.collected["acreage"] = norm
        except ValueError:
            pass

    next_field = _next_missing_field(state)
    state.current_field = next_field
    if next_field is None:
        validated, errors = _validate_collected(state)
        if validated is None or errors:
            state.validation_errors = errors
            bad_field = next(iter(errors.keys()), "farm_name")
            state.current_field = bad_field if bad_field in _PROMPT_FOR_FIELD else "farm_name"
            prompt_key = _PROMPT_FOR_FIELD[state.current_field]
            msg = get_spoken_prompt(lang, prompt_key)
            state.last_prompt = msg
            return DialogueTurnResult(
                status="collecting",
                reply_text=msg,
                prompt_key=prompt_key,
                current_field=state.current_field,
                needs_confirmation=False,
                validation_errors=errors,
            )
        state.status = "awaiting_confirmation"
        summary = _build_confirmation_summary(state)
        msg = get_spoken_prompt(lang, "confirm_profile", summary=summary)
        state.last_prompt = msg
        return DialogueTurnResult(
            status="awaiting_confirmation",
            reply_text=msg,
            prompt_key="confirm_profile",
            current_field=None,
            needs_confirmation=True,
        )

    prompt_key = _PROMPT_FOR_FIELD[next_field]
    msg = get_spoken_prompt(lang, prompt_key)
    state.last_prompt = msg
    return DialogueTurnResult(
        status="collecting",
        reply_text=msg,
        prompt_key=prompt_key,
        current_field=next_field,
        needs_confirmation=False,
    )
