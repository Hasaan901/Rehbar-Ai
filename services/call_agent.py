"""Rehbar Calling Session — Phone-call style turn-by-turn agent service.

Designed for farmers who prefer speaking over reading/writing. Reuses the
existing deterministic farm-profile dialogue (`services.voice.dialogue`) and
runs `services.season_planner.run_season_planner()` when the farmer confirms.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from models.voice import VoiceLanguage
from services.global_units import format_money
from services.season_planner import SeasonPlanResult, run_season_planner
from services.voice.dialogue import (
    FarmDialogueState,
    process_dialogue_turn,
    start_farm_dialogue,
)


@dataclass
class CallTurn:
    speaker: str  # "rehbar" | "farmer"
    text: str


@dataclass
class CallSessionState:
    active: bool = False
    language: VoiceLanguage = "ur"
    dialogue: FarmDialogueState | None = None
    transcript: list[CallTurn] = field(default_factory=list)
    last_plan: SeasonPlanResult | None = None
    ended_summary: str | None = None


_ENGLISH_PROMPTS: dict[str, str] = {
    "ask_farm_name": "Assalam-o-Alaikum! I am Rehbar. Let us plan your farm together. What would you like to call your farm?",
    "ask_district": "Which district is your farm in — Sheikhupura, Faisalabad, or Bahawalpur?",
    "ask_acreage": "How much land do you have? You can say acres or kanals.",
    "ask_previous_crop": "Which crop did you grow last season? Or say unknown.",
    "ask_next_season": "Which season are you planning for — Rabi (winter) or Kharif (summer)?",
    "ask_irrigation": "How is your water access — reliable, limited, rainfed, or unknown?",
    "ask_soil_texture": "What type of soil do you have — sandy, loamy, clayey, or unknown?",
    "ask_budget": "What is your total farm budget? You can say rupees, thousands, or lakhs.",
    "ask_soil_ph": "If you have a soil pH test result, tell me now — otherwise say skip or unknown.",
    "confirm_profile": "Please confirm: {summary}. Should I save this plan? Say yes or no.",
    "profile_saved": "Your farm plan is saved! Here is your quick weather, crop, and safety summary.",
    "profile_cancelled": "No problem, nothing was saved. You can start again anytime.",
}


def _spoken_reply(lang: VoiceLanguage, prompt_key: str, fallback: str) -> str:
    if lang == "en":
        return _ENGLISH_PROMPTS.get(prompt_key, fallback)
    return fallback


def build_spoken_plan_summary(plan: SeasonPlanResult, lang: VoiceLanguage) -> str:
    """Create a short, easy-to-hear summary suitable for a phone call."""
    parts: list[str] = []
    if plan.climate_summary and plan.climate_summary.get("avg_annual_rainfall_mm") is not None:
        rain = plan.climate_summary["avg_annual_rainfall_mm"]
        if lang == "ur":
            parts.append(f"آپ کے علاقے کی اوسط سالانہ بارش تقریباً {rain} ملی میٹر ہے۔")
        elif lang == "pa":
            parts.append(f"تہاڈے علاقے دی اوسط سالانہ بارش تقریباً {rain} ملی میٹر اے۔")
        else:
            parts.append(f"Average yearly rainfall in your area is about {rain} mm.")
    if plan.crop_facts:
        names = ", ".join(f"{f['label']} ({f['planting_window']})" for f in plan.crop_facts[:3])
        if lang == "ur":
            parts.append(f"بوائی کے اوقات: {names}۔")
        elif lang == "pa":
            parts.append(f"بیجائی دے ویلے: {names}۔")
        else:
            parts.append(f"Usual planting windows: {names}.")
    if plan.economics_summary:
        e = plan.economics_summary
        cur = e["currency_code"]
        if e.get("total_cost") is not None and e.get("breakeven_price") is not None:
            cost_s = format_money(e["total_cost"], cur)
            safe_s = format_money(e["breakeven_price"], cur)
            if lang == "ur":
                parts.append(f"گندم کا مثالی کل خرچ تقریباً {cost_s} ہے اور {safe_s} فی من سے اوپر بیچنے پر نقصان سے حفاظت رہتی ہے۔")
            elif lang == "pa":
                parts.append(f"کنک دا مثالی کل خرچ تقریباً {cost_s} اے تے {safe_s} فی من توں اتے ویچن نال نقصان توں بچا رہندا اے۔")
            else:
                parts.append(f"For an illustrative Wheat plan, total cost is about {cost_s}, and selling above {safe_s} per maund keeps you safe from loss.")
    if not parts:
        return "Your plan is ready to review on screen." if lang == "en" else "آپ کا منصوبہ اسکرین پر تیار ہے۔"
    return " ".join(parts)


def start_call(language: VoiceLanguage = "ur") -> CallSessionState:
    """Start a fresh live Rehbar calling session."""
    dialogue_lang: VoiceLanguage = "ur" if language == "en" else language
    state, turn = start_farm_dialogue(dialogue_lang)
    if language == "en":
        greeting = _ENGLISH_PROMPTS["ask_farm_name"]
    elif language == "pa":
        greeting = "السلام علیکم! میں رہبر آں۔ آؤ مل کے تہاڈے کھیت دا منصوبہ بنائیے۔ " + turn.reply_text
    else:
        greeting = "السلام علیکم! میں رہبر ہوں۔ آئیں مل کر آپ کے فارم کا منصوبہ بناتے ہیں۔ " + turn.reply_text
    return CallSessionState(
        active=True,
        language=language,
        dialogue=state,
        transcript=[CallTurn(speaker="rehbar", text=greeting)],
    )


def submit_call_turn(
    session: CallSessionState,
    utterance: str,
    *,
    owner_id: str | None,
    db_path: Path,
) -> CallSessionState:
    """Process one spoken/typed caller turn during an active call."""
    if not session.active or session.dialogue is None:
        return session
    cleaned = (utterance or "").strip()
    if not cleaned:
        return session

    session.transcript.append(CallTurn(speaker="farmer", text=cleaned))
    result = process_dialogue_turn(
        session.dialogue,
        cleaned,
        db_path=db_path,
        owner_id=owner_id,
    )
    reply = result.reply_text
    if session.language == "en":
        if result.prompt_key == "confirm_profile":
            c = session.dialogue.collected
            summary = f"{c.get('farm_name')}, {c.get('district_id')}, {c.get('acreage')} acres, {c.get('next_season')}, budget {c.get('seasonal_budget_pkr')} PKR"
            reply = _ENGLISH_PROMPTS["confirm_profile"].format(summary=summary)
        elif result.prompt_key in _ENGLISH_PROMPTS:
            reply = _ENGLISH_PROMPTS[result.prompt_key]

    session.transcript.append(CallTurn(speaker="rehbar", text=reply))

    # Automatically run the Season Planner once the farmer approves & saves!
    if result.saved_profile is not None:
        plan = run_season_planner(
            "",
            active_farm=result.saved_profile,
            include_demo_wheat=True,
            currency_code="PKR",
        )
        session.last_plan = plan
        spoken = build_spoken_plan_summary(plan, session.language)
        session.transcript.append(CallTurn(speaker="rehbar", text=spoken))
        session.ended_summary = spoken
    return session


def end_call(session: CallSessionState) -> CallSessionState:
    """Gracefully end the current calling session."""
    session.active = False
    if session.language == "ur":
        bye = "کال کا شکریہ۔ اللہ حافظ — رہبر ہمیشہ آپ کی مدد کے لیے تیار ہے۔"
    elif session.language == "pa":
        bye = "کال دا شکریہ۔ اللہ حافظ — رہبر ہمیشہ تہاڈی مدد لئی حاضر اے۔"
    else:
        bye = "Thank you for calling Rehbar. We are always here to help you plan safely."
    session.transcript.append(CallTurn(speaker="rehbar", text=bye))
    return session
