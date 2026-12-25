"""Verify production source boundaries against the M04-R2 review inventory."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIXES = ("engine", "models", "services", "storage", "views", "ui",
            "data", "assets", ".streamlit")
ROOT_FILES = ("app.py", "config.py", "requirements.txt", "requirements-dev.txt")


def test_m05_runtime_scope_against_m04():
    manifest = json.loads((ROOT / "docs/M05_RUNTIME_SCOPE_BASELINE.json").read_text())
    baseline = manifest["baseline_runtime_sha256"]
    allowed = set(manifest["allowed_m05_runtime_changes"]) | {
        "engine/economics.py", "models/economics.py",
        "engine/economic_scenarios.py", "models/economic_scenarios.py",
        "services/economics_service.py", "views/economics.py",
        "ui/economic_translations.py",
        # M07-A adds a separate evidence boundary; it does not alter M05 runtime logic.
        "models/assistant_evidence.py", "services/assistant_evidence.py",
            "views/farm_profile.py",
        # M07-B adds a separate local explanation workflow and UI.
        "services/assistant.py", "services/assistant_context.py",
        "services/assistant_workflow.py", "ui/assistant_translations.py",
        "views/assistant.py", "views/rotation.py",
        # The user's accelerated delivery explicitly authorizes the dashboard,
        # report, Overview content and shell integration as isolated views.
        "services/planning_dashboard.py", "services/farm_report.py",
        "views/dashboard.py", "views/report.py", "views/overview.py",
        # M09-R1 bundles the licensed font used exclusively by RTL PDF export.
        "assets/fonts/NotoNastaliqUrdu[wght].ttf", "assets/fonts/OFL.txt", "assets/fonts/README.md",
        # M10 classifies local Chromium/Playwright as an application runtime
        # dependency required by the already implemented PDF report.
        "requirements.txt", "requirements-dev.txt",
        # D01-D05 deployment hardening: authentication, owner-scoped isolation,
        # conversation history, rate limiting, AI optimization, and hardened server config.
        "config.py", ".streamlit/config.toml",
        "models/farm_profile.py", "storage/database.py",
        "storage/farm_repository.py", "storage/conversation_repository.py",
        "services/auth.py", "services/climate.py", "views/auth.py", "views/climate.py",
        # M11-A adds the feature-flagged, ephemeral voice accessibility foundation.
        # assets/styles.css was also modified in pre-existing commit 5f0cfc3 and extended for .voice-page.
        "assets/styles.css",
        "models/voice.py", "services/voice/__init__.py", "services/voice/audio.py",
        "services/voice/readiness.py", "ui/voice_translations.py", "views/voice_assistant.py",
        # M11-B through M11-E add provider-independent ASR/TTS, deterministic dialogue, and M02-M09 orchestration.
        "services/voice/asr.py", "services/voice/intent.py",
        "services/voice/localization.py", "services/voice/tts.py",
        "services/voice/dialogue.py", "services/voice/orchestration.py",
        "assets/voice/ur/README.md", "assets/voice/pa/README.md",
        "assets/voice/pa/PROMPTS_TO_RECORD.md",
        "ui/voice_input.py",
        # Interactive Punjab NASA climate-shift map & 1-click demo loader.
        "views/climate_map_widget.py", "services/demo_loader.py",
        # Google OAuth 2.0 verification helper & redesigned login page.
        "services/google_auth.py", "assets/login_hero.jpg",
        # Rehbar rebrand, global units/currencies, Season Planner (agentic AI), and Calling Session.
        "ui/layout.py", "services/global_units.py", "services/season_planner.py",
        "services/call_agent.py", "views/season_planner.py", "views/call_session.py",
        # Agentic upgrades: regional packs, Watchdog, Batai, Alert Engine, Govt Bridge, Voice Co-Pilot.
        "app.py", "data/regions.yaml", "services/regions.py", "services/watchdog_agent.py",
        "services/batai.py", "storage/extension_tables.py", "services/alert_engine.py",
        "services/govt_bridge.py", "services/copilot_orchestrator.py",
        "views/copilot_home.py", "views/govt_portal.py",
        # Rehbar AI Next-Gen platform (Stages 1-6): RBAC, onboarding, 14-module dashboard,
        # central AI assistant, extension portal, schemes, early warnings, regional maps.
        "storage/nextgen_tables.py", "services/rbac.py", "services/onboarding_service.py",
        "services/schemes_service.py", "services/early_warnings.py", "services/extension_service.py",
        "views/onboarding.py", "views/central_assistant.py", "views/farmer_platform.py",
        "views/extension_portal.py", "views/regional_maps.py",
        # Shared editorial UI component helpers (escaped page_header, status_pill, editorial_banner).
        "ui/components.py",
        # Free cloud + local speech foundation (Groq Whisper + edge-tts).
        "services/voice/cloud_speech.py",
        # Step 1 Welcome Assistant (tour_guide).
        "views/tour_guide.py",
        # Floating bottom-right Voice AI Agent widget.
        "views/floating_voice_agent.py",
    }
    files = set(ROOT / name for name in ROOT_FILES)
    for prefix in PREFIXES:
        files.update(path for path in (ROOT / prefix).rglob("*") if path.is_file()
                     and "__pycache__" not in path.parts
                     and path.suffix not in {".pyc", ".pyo"}
                     and path.relative_to(ROOT).as_posix() != ".streamlit/secrets.toml"
                     and not (prefix == "data" and
                              path.relative_to(ROOT).parts[1] in {"cache", "runtime"}
                              and path.name != ".gitkeep"))
    actual = {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in files}
    assert not set(baseline) - set(actual), "Approved runtime files removed"
    changed = {name for name, digest in actual.items() if baseline.get(name) != digest}
    assert changed <= allowed, f"Unexpected runtime changes: {sorted(changed - allowed)}"
    # App routing must keep M02-M06 pages and the later dashboard boundaries.
    app = (ROOT / "app.py").read_text()
    assert 'elif st.session_state.page=="rotation": rotation.render(st.session_state.language, owner_id=owner_id)' in app
    assert 'elif st.session_state.page=="assistant": assistant.render(st.session_state.language, owner_id=owner_id)' in app
