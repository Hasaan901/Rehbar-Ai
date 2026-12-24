"""Small local-only Ollama REST client; no cloud fallback."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Any
import requests
import config
from urllib.parse import urlsplit

def _local_endpoint(base_url: str | None = None) -> str:
    """Return a validated loopback Ollama URL; never resolve arbitrary hosts."""
    url = (base_url or config.OLLAMA_BASE_URL).rstrip("/")
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        port = parts.port or 80
    except ValueError as exc:
        raise OllamaError("The configured inference endpoint is invalid.") from exc
    if (parts.scheme != "http" or host not in {"127.0.0.1", "::1"}
            or parts.username or parts.password or parts.path not in {"", "/"}
            or parts.query or parts.fragment or not (1 <= port <= 65535)):
        raise OllamaError("Inference is restricted to an approved local Ollama endpoint.")
    return url

def _reject_redirect(response: requests.Response) -> None:
    if 300 <= getattr(response, "status_code", 0) < 400:
        raise OllamaError("The local Ollama endpoint attempted a redirect.")

def _bounded_timeout(value: float | None, default: float, maximum: float) -> float:
    try:
        timeout = float(default if value is None else value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise OllamaError("The local inference timeout is invalid.") from exc
    if not math.isfinite(timeout) or timeout <= 0:
        raise OllamaError("The local inference timeout is invalid.")
    return min(timeout, maximum)
@dataclass(frozen=True)
class OllamaStatus:
    available: bool
    model_available: bool
    message: str
    models: tuple[str, ...] = ()
class OllamaError(RuntimeError):
    """A clear, user-displayable local model error."""
def check_ollama(base_url: str | None = None, model: str | None = None, timeout: float | None = None) -> OllamaStatus:
    try:
        url = _local_endpoint(base_url)
    except OllamaError as exc:
        return OllamaStatus(False, False, str(exc))
    required = model or config.OLLAMA_MODEL
    try:
        response = requests.get(f"{url}/api/tags", timeout=_bounded_timeout(timeout, config.OLLAMA_CONNECT_TIMEOUT, 15), allow_redirects=False)
        _reject_redirect(response)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            return OllamaStatus(False, False, "Ollama returned an invalid model list.")
        entries = payload.get("models")
        if not isinstance(entries, list):
            return OllamaStatus(False, False, "Ollama returned an invalid model list.")
        names = tuple(item["name"] for item in entries if isinstance(item, dict) and isinstance(item.get("name"), str))
        found = required in names
        message = f"{required} is available." if found else f"Ollama is running; {required} is not installed."
        return OllamaStatus(True, found, message, names)
    except requests.Timeout:
        return OllamaStatus(False, False, "Ollama check timed out.")
    except requests.ConnectionError:
        return OllamaStatus(False, False, "Ollama is unavailable. Start the local Ollama app or service.")
    except OllamaError as exc:
        return OllamaStatus(False, False, str(exc))
    except (requests.RequestException, ValueError) as exc:
        return OllamaStatus(False, False, f"Ollama check failed: {exc}")
def generate(prompt: str, *, language: str = "English", base_url: str | None = None, model: str | None = None, timeout: float | None = None) -> dict[str, Any]:
    url = _local_endpoint(base_url)
    selected = model or config.OLLAMA_MODEL
    try:
        response = requests.post(f"{url}/api/generate", json={"model": selected, "prompt": f"Explain the supplied information in {language}. Preserve every numerical value exactly; do not calculate or change values.\n\n{prompt}", "stream": False, "options": {"num_ctx": 2048, "num_predict": 300}}, timeout=_bounded_timeout(timeout, config.OLLAMA_INFERENCE_TIMEOUT, 180), allow_redirects=False)
        _reject_redirect(response)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("response"), str):
            raise OllamaError("Ollama returned a malformed generation response.")
        if len(payload["response"].encode("utf-8")) > 8192:
            raise OllamaError("Ollama returned an oversized generation response.")
        return payload
    except requests.Timeout as exc:
        raise OllamaError("The local model request timed out.") from exc
    except requests.ConnectionError as exc:
        raise OllamaError("Ollama is unavailable. Start the local Ollama app or service.") from exc
    except requests.RequestException as exc:
        raise OllamaError(f"Ollama request failed: {exc}") from exc
    except ValueError as exc:
        raise OllamaError("Ollama returned invalid JSON.") from exc

def generate_structured(prompt: str, *, output_schema: dict[str, Any], base_url: str | None = None,
                        model: str | None = None, timeout: float | None = None,
                        num_ctx: int = 4096, num_predict: int = 300, temperature: int | float = 0) -> dict[str, Any]:
    """Single non-streamed, schema-constrained local inference request."""
    url = _local_endpoint(base_url)
    selected = model or config.OLLAMA_MODEL
    try:
        response = requests.post(f"{url}/api/generate", json={"model": selected,
            "prompt": prompt, "format": output_schema, "stream": False,
            "options": {"num_ctx": int(num_ctx), "num_predict": int(num_predict), "temperature": temperature}},
            timeout=_bounded_timeout(timeout, config.OLLAMA_INFERENCE_TIMEOUT, 180), allow_redirects=False)
        _reject_redirect(response)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("response"), str):
            raise OllamaError("Ollama returned a malformed generation response.")
        if len(payload["response"].encode("utf-8")) > 8192:
            raise OllamaError("Ollama returned an oversized generation response.")
        return payload
    except requests.Timeout as exc:
        raise OllamaError("The local model request timed out.") from exc
    except requests.ConnectionError as exc:
        raise OllamaError("Ollama is unavailable. Start the local Ollama app or service.") from exc
    except requests.RequestException as exc:
        raise OllamaError("The local model request failed.") from exc
    except ValueError as exc:
        raise OllamaError("Ollama returned invalid JSON.") from exc
