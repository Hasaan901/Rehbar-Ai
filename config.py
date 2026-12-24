"""Central application configuration."""
from __future__ import annotations
import os
from pathlib import Path
from models.crop_identity import CROP_IDENTITIES, FARM_CONTEXT_CROPS
APP_NAME = "Rehbar Ai"
APP_VERSION = "0.1.0"
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("KISAN_DATA_DIR", str(PROJECT_ROOT / "data"))).expanduser()
CACHE_DIR = Path(os.getenv("KISAN_CACHE_DIR", str(DATA_DIR / "cache"))).expanduser()
RUNTIME_DIR = Path(os.getenv("KISAN_RUNTIME_DIR", str(DATA_DIR / "runtime"))).expanduser()
DATABASE_PATH = Path(os.getenv("KISAN_DATABASE_PATH", str(RUNTIME_DIR / "kisan_ai.sqlite3"))).expanduser()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
OLLAMA_CONNECT_TIMEOUT = float(os.getenv("OLLAMA_CONNECT_TIMEOUT", "3"))
OLLAMA_INFERENCE_TIMEOUT = float(os.getenv("OLLAMA_INFERENCE_TIMEOUT", "180"))
DEFAULT_LANGUAGE = os.getenv("KISAN_DEFAULT_LANGUAGE", "English")
# Stable identifiers are persisted; display names are translated separately.
PILOT_DISTRICTS = {
    "sheikhupura": "Sheikhupura",
    "faisalabad": "Faisalabad",
    "bahawalpur": "Bahawalpur",
}
SUPPORTED_DISTRICTS = tuple(PILOT_DISTRICTS.values())
CROP_OPTIONS = {**CROP_IDENTITIES, **FARM_CONTEXT_CROPS}
CLIMATE_PERIOD = (2006, 2025)
CLIMATE_FORECAST_FRESHNESS_HOURS = int(os.getenv("KISAN_CLIMATE_FORECAST_FRESHNESS_HOURS", "3"))
AUTH_SESSION_TTL_SECONDS = int(os.getenv("KISAN_SESSION_TTL_SECONDS", str(8 * 3600)))
AUTH_MAX_FAILED_LOGINS = int(os.getenv("KISAN_MAX_FAILED_LOGINS", "5"))
AUTH_LOCKOUT_SECONDS = int(os.getenv("KISAN_LOCKOUT_SECONDS", str(15 * 60)))
ALLOW_SELF_REGISTRATION = os.getenv("KISAN_ALLOW_SELF_REGISTRATION", "true").strip().lower() in {"1", "true", "yes"}
ALLOW_DEMO_LOGIN = os.getenv("KISAN_ALLOW_DEMO_LOGIN", "true").strip().lower() in {"1", "true", "yes"}
ASSISTANT_RATE_LIMIT_REQUESTS = int(os.getenv("KISAN_ASSISTANT_RATE_LIMIT_REQUESTS", "20"))
ASSISTANT_RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("KISAN_ASSISTANT_RATE_LIMIT_WINDOW_SECONDS", "60"))
# M11-A voice accessibility settings (feature-flagged, ephemeral in-memory audio).
VOICE_ENABLED = os.getenv("KISAN_VOICE_ENABLED", "true").strip().lower() in {"1", "true", "yes"}
WHISPER_MODEL_ID = os.getenv("KISAN_WHISPER_MODEL", "openai/whisper-large-v3-turbo")
VOICE_MIN_DURATION_SECONDS = float(os.getenv("KISAN_VOICE_MIN_DURATION_SECONDS", "0.4"))
VOICE_MAX_DURATION_SECONDS = float(os.getenv("KISAN_VOICE_MAX_DURATION_SECONDS", "60"))
VOICE_MAX_BYTES = int(os.getenv("KISAN_VOICE_MAX_BYTES", str(10 * 1024 * 1024)))
VOICE_SILENCE_RMS_THRESHOLD = float(os.getenv("KISAN_VOICE_SILENCE_RMS_THRESHOLD", "0.008"))
# Non-commercial TTS models (e.g. facebook/mms-tts-urd-script_arabic, CC-BY-NC-4.0)
# must be disabled for commercial production deployments.
ALLOW_NONCOMMERCIAL_TTS = os.getenv("KISAN_ALLOW_NONCOMMERCIAL_TTS", "true").strip().lower() in {"1", "true", "yes"}
def ensure_runtime_directories() -> None:
    for path in (DATA_DIR, CACHE_DIR, RUNTIME_DIR):
        path.mkdir(parents=True, exist_ok=True)
