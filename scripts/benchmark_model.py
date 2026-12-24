from __future__ import annotations
import json
import sys
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import requests
import config
from services.assistant import OllamaError, check_ollama, generate

PAYLOAD = "Synthetic benchmark only, not agricultural evidence: rainfall = 412 mm; irrigation = 3 events; yield scenario = 5.2 tonnes per hectare. Explain these figures without changing any numerical value."
VALUES = ("412", "3", "5.2")

def measured(response: dict, elapsed: float) -> dict:
    duration_ns = response.get("eval_duration")
    generated = response.get("eval_count")
    text = response.get("response", "")
    numeric_strings_present = {value: value in text for value in VALUES}
    return {
        "latency_seconds": round(elapsed, 3),
        "model_load_duration_ns": response.get("load_duration"),
        "prompt_tokens": response.get("prompt_eval_count"),
        "prompt_processing_duration_ns": response.get("prompt_eval_duration"),
        "generated_tokens": generated,
        "generation_duration_ns": duration_ns,
        "generation_tokens_per_second": round(generated / (duration_ns / 1e9), 3) if isinstance(generated, (int, float)) and isinstance(duration_ns, (int, float)) and duration_ns > 0 else None,
        "ollama_generation_duration_ns": duration_ns,
        "response": text,
        "numeric_strings_present": numeric_strings_present,
        "all_numeric_strings_present": all(numeric_strings_present.values()),
        "semantic_accuracy_status": "not_assessed",
        "language_quality_status": "not_assessed",
    }

def main() -> int:
    status = check_ollama()
    report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "model": config.OLLAMA_MODEL, "synthetic_payload": PAYLOAD, "benchmark_configuration": {"endpoint": config.OLLAMA_BASE_URL, "api_route": "/api/generate", "endpoint_type": "local Ollama REST API", "prompt_template": "Explain the supplied information in {language}. Preserve every numerical value exactly; do not calculate or change values.\\n\\n{synthetic_payload}", "languages": ["English", "Urdu"], "request_sequence": ["first English request", "warm English request", "Urdu explanation"], "stream": False, "options": {"num_ctx": 2048, "num_predict": 300}, "sampling_parameters": "Ollama defaults; no other sampling parameters supplied", "connection_timeout_seconds": config.OLLAMA_CONNECT_TIMEOUT, "inference_timeout_seconds": config.OLLAMA_INFERENCE_TIMEOUT, "latency_measurement": "time.perf_counter around complete non-streaming generate request", "one_request_at_a_time": True, "os_cold_cache_claim": False}, "ollama_available": status.available, "model_available": status.model_available, "tests": {}, "runtime": {}, "memory_pressure_observation": "Not measured; no portable low-overhead memory-pressure API was used."}
    if not status.available or not status.model_available:
        report["error"] = status.message
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 1
    model_entry = next((entry for entry in requests.get(f"{config.OLLAMA_BASE_URL}/api/tags", timeout=config.OLLAMA_CONNECT_TIMEOUT).json().get("models", []) if entry.get("name") == config.OLLAMA_MODEL), {})
    report["model_size_bytes"] = model_entry.get("size")
    report["model_size_gib"] = round(model_entry["size"] / 1024**3, 3) if model_entry.get("size") else None
    try:
        loaded = requests.get(f"{config.OLLAMA_BASE_URL}/api/ps", timeout=config.OLLAMA_CONNECT_TIMEOUT).json().get("models", [])
        report["model_was_resident_before_benchmark"] = any(entry.get("name") == config.OLLAMA_MODEL for entry in loaded)
    except (requests.RequestException, ValueError):
        report["model_was_resident_before_benchmark"] = None
    report["first_request_latency_label"] = "warm-request latency; model was already resident" if report["model_was_resident_before_benchmark"] else "model cold-start request; model was not resident before call; OS cache state was not measured"
    try:
        for name, language in (("first_request_english", "English"), ("warm_request_english", "English"), ("urdu_explanation", "Urdu")):
            start = time.perf_counter()
            response = generate(PAYLOAD, language=language)
            report["tests"][name] = measured(response, time.perf_counter() - start)
        try:
            report["runtime"] = requests.get(f"{config.OLLAMA_BASE_URL}/api/version", timeout=config.OLLAMA_CONNECT_TIMEOUT).json()
        except (requests.RequestException, ValueError):
            report["runtime"] = {"status": "version endpoint not available"}
        if platform.system() == "Darwin":
            try:
                pressure = subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True, timeout=5, check=False)
                report["memory_pressure_observation"] = {"command": "memory_pressure -Q", "return_code": pressure.returncode, "output": pressure.stdout.strip() or pressure.stderr.strip(), "scope": "system-wide spot check; not attributable to Ollama"}
            except (OSError, subprocess.TimeoutExpired) as exc:
                report["memory_pressure_observation"] = {"command": "memory_pressure -Q", "error": str(exc)}
        else:
            report["memory_pressure_observation"] = "Not available on this operating system."
        report["success"] = True
        report["all_numeric_strings_present"] = all(result["all_numeric_strings_present"] for result in report["tests"].values())
        report["semantic_accuracy_status"] = "not_assessed"
        report["language_quality_status"] = "not_assessed"
    except OllamaError as exc:
        report["success"] = False
        report["error"] = str(exc)
    evidence_name = f"model_benchmark_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    report["evidence_file"] = evidence_name
    evidence = config.PROJECT_ROOT / "docs" / "evidence" / "M01" / evidence_name
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report.get("success") else 1

if __name__ == "__main__":
    raise SystemExit(main())
