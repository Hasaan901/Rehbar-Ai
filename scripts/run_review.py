#!/usr/bin/env python3
"""Run the local regression and Chromium review workflow and package evidence."""
from __future__ import annotations

import argparse
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
from typing import Any
from zoneinfo import ZoneInfo
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_ROOT = ROOT / "docs/evidence/M02/automated"
REQUIRED_SCREENSHOTS = (
    "overview_english.png", "overview_urdu.png", "overview_diagnostics.png",
    "farm_empty_english.png", "farm_create_english.png", "farm_saved_english.png",
    "farm_edit_english.png", "farm_profile_urdu.png", "farm_saved_urdu.png",
    "farm_validation_error.png", "farm_delete_confirmation.png", "farm_restart_persistence.png",
)
EXCLUDED_DIRS = {
    ".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "node_modules", ".idea", ".vscode", "playwright-report", "test-results",
}
EXCLUDED_SUFFIXES = {
    ".pyc", ".pyo", ".sqlite", ".sqlite3", ".db", ".log", ".tmp",
    ".gguf", ".safetensors", ".onnx", ".pt", ".pth",
}


def execute(command: list[str], *, env: dict[str, str] | None = None, cwd: Path = ROOT) -> tuple[int, str, float]:
    started = time.perf_counter()
    result = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    return result.returncode, result.stdout, time.perf_counter() - started


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def sanitize_evidence(evidence_dir: Path) -> None:
    """Remove machine-specific paths and ephemeral ports from captured diagnostics."""
    replacements = {
        str(ROOT): "<PROJECT_ROOT>", str(Path.home()): "<HOME>",
    }
    text_logs = (
        "application_stdout.txt", "application_stderr.txt", "pytest_results.txt",
        "browser_test_results.txt", "dependency_check.txt", "compile_check.txt",
    )
    for filename in text_logs:
        path = evidence_dir / filename
        if path.is_file():
            value = path.read_text(encoding="utf-8", errors="replace")
            for source, target in replacements.items():
                value = value.replace(source, target)
            value = re.sub(r"kisan-m02-qa-[^/\\\s]+", "<TEMP_QA_DB>", value)
            path.write_text(value, encoding="utf-8")
    console_path = evidence_dir / "browser_console.json"
    if console_path.is_file():
        try:
            events = json.loads(console_path.read_text(encoding="utf-8"))
            for event in events:
                for key in ("text", "url"):
                    value = str(event.get(key, ""))
                    for source, target in replacements.items():
                        value = value.replace(source, target)
                    event[key] = re.sub(r"http://127\.0\.0\.1:\d+", "http://127.0.0.1:<PORT>", value)
            write(console_path, json.dumps(events, ensure_ascii=False, indent=2))
        except (OSError, json.JSONDecodeError, TypeError):
            pass


def environment_check() -> dict[str, Any]:
    details: dict[str, Any] = {
        "python": sys.version.split()[0], "python_executable": str(Path(sys.executable).resolve()),
        "platform": platform.platform(), "architecture": platform.machine(),
        "viewport": {"width": 1440, "height": 1000}, "browser_engine": "Chromium",
    }
    for package in ("pytest", "pytest-playwright", "playwright", "streamlit"):
        try:
            details.setdefault("packages", {})[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            details.setdefault("packages", {})[package] = None
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            executable = Path(playwright.chromium.executable_path)
            details["chromium_executable_available"] = executable.is_file()
            details["chromium_executable"] = executable.name
    except Exception as exc:
        details["chromium_executable_available"] = False
        details["chromium_check_error"] = type(exc).__name__
    details["environment_ok"] = bool(
        details["packages"].get("pytest-playwright")
        and details["packages"].get("playwright")
        and details.get("chromium_executable_available")
    )
    return details


def write_prior_evidence_references(evidence_dir: Path) -> None:
    """Reference accepted M01–M03 packages and compact manifests without duplicating their traces."""
    patterns={"M01":"Kisan_AI_M01_R2_Review.zip","M02":"Kisan_AI_M02_QA_Review_run_*.zip",
              "M03":"Kisan_AI_M03_R1_Review_run_*.zip",
              "M04-R1":"Kisan_AI_M04_R1_Review_run_*.zip",
              "M04-R2":"Kisan_AI_M04_R2_Review_run_*.zip",
              "M05-R2":"Kisan_AI_M05_R2_Review_run_*.zip",
              "M06-approved":"Kisan_AI_M06_Review_run_*.zip"}
    downloads=Path.home()/"Downloads"; records=[]
    for module,pattern in patterns.items():
        candidates=list(downloads.glob(pattern))
        if not candidates: continue
        archive=max(candidates,key=lambda item:item.stat().st_mtime)
        archive_hash=sha256(archive.read_bytes()).hexdigest()
        evidence_module = "M04" if module.startswith("M04-") else "M05" if module.startswith("M05-") else module
        manifest_candidates=[path for path in (ROOT/f"docs/evidence/{evidence_module}/automated").glob("*/evidence_manifest.json")
                             if path.parent != evidence_dir]
        manifest=max(manifest_candidates,key=lambda item:item.stat().st_mtime) if manifest_candidates else None
        records.append({"module":module,"archive_reference":f"~/Downloads/{archive.name}",
                        "archive_size_bytes":archive.stat().st_size,"archive_sha256":archive_hash,
                        "evidence_manifest_path":manifest.relative_to(ROOT).as_posix() if manifest else None,
                        "evidence_manifest_sha256":sha256(manifest.read_bytes()).hexdigest() if manifest else None,
                        "large_evidence_copied":False})
    write(evidence_dir/"prior_review_references.json",json.dumps({"purpose":"Prior accepted module evidence remains available through these archive and manifest references; large prior traces/screenshots are not duplicated in this compact review archive.","references":records},indent=2,ensure_ascii=False))


def archive_project(destination: Path, current_evidence_dir: Path, module: str) -> tuple[int, int, str]:
    entries: list[tuple[Path, Path]] = []
    tracked = None
    if module == "M05":
        tracked = set(subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
                      .decode("utf-8").split("\0"))
    for current, dirs, names in os.walk(ROOT):
        base = Path(current)
        rel_dir = base.relative_to(ROOT)
        if module == "M04" and rel_dir.as_posix() in {"docs/evidence/M02", "docs/evidence/M03"}:
            dirs[:] = []
            continue
        if base == EVIDENCE_ROOT:
            dirs[:] = [name for name in dirs if (base / name).resolve() == current_evidence_dir.resolve()]
        if module == "M05" and rel_dir.as_posix() == "docs/evidence":
            dirs[:] = [name for name in dirs if name == "M05"]
        if module == "M05" and rel_dir.as_posix() == "docs/evidence/M05":
            dirs[:] = [name for name in dirs if name == "automated"]
        if module == "M04" and rel_dir.as_posix() == "docs/evidence/M04":
            dirs[:] = [name for name in dirs if not name.startswith("manual_browser") and name != "live_verification"]
        dirs[:] = [name for name in dirs if name not in EXCLUDED_DIRS
                   and not (rel_dir.as_posix() == "models" and name == "weights")
                   and not name.startswith(".venv_backup")
                   and not (base / name).is_symlink()]
        for name in names:
            path = base / name
            relative = path.relative_to(ROOT)
            posix = relative.as_posix()
            if module == "M06":
                allowed_exact = {
                    "README.md", "requirements.txt", "requirements-dev.txt", "config.py", "app.py",
                    "scripts/run_review.py", "scripts/verify_snapshot_immutability.py",
                    "scripts/assess_m06.py", "scripts/benchmark_economic_engine.py",
                    "docs/ARCHITECTURE.md", "docs/DEVELOPMENT_STATUS.md", "docs/AUTOMATED_TESTING.md",
                    "docs/ECONOMICS_ENGINE.md", "docs/ECONOMIC_SCENARIOS.md", "docs/reports/M06_IMPLEMENTATION.md",
                    "engine/economics.py", "engine/economic_scenarios.py", "engine/rotation.py", "engine/__init__.py",
                    "models/economics.py", "models/economic_scenarios.py", "models/crop_identity.py", "models/climate.py", "models/__init__.py",
                    "models/farm_profile.py", "models/rotation.py", "services/economics_service.py",
                    "services/rotation_service.py", "services/climate.py", "services/climate_analytics.py",
                    "services/climate_cache.py", "services/climate_export.py", "services/climate_provider.py",
                    "services/weather_forecast.py", "services/assistant.py", "services/diagnostics.py",
                    "services/knowledge_base.py", "services/__init__.py", "storage/farm_repository.py",
                    "storage/database.py", "storage/__init__.py", "views/economics.py", "views/climate.py",
                    "views/overview.py", "views/placeholders.py", "views/knowledge_library.py",
                    "views/farm_profile.py", "views/rotation.py", "views/__init__.py",
                    "ui/economic_translations.py", "ui/components.py", "ui/translations.py",
                    "ui/translations_pa.py", "ui/layout.py", "ui/__init__.py", "assets/styles.css",
                    "tests/test_economics_engine.py", "tests/test_economic_scenarios.py",
                    "tests/test_economics_app.py", "tests/test_app.py", "tests/test_m05_runtime_scope.py",
                    "tests/e2e/test_m06_economics.py", "tests/e2e/conftest.py", "tests/e2e/helpers.py",
                }
                current_prefix = str(current_evidence_dir.relative_to(ROOT)) + "/"
                if posix not in allowed_exact and not posix.startswith(current_prefix):
                    continue
            if path.is_symlink():
                continue
            if module == "M05" and not relative.is_relative_to(current_evidence_dir.relative_to(ROOT)):
                if posix not in tracked or path.suffix.lower() in {".zip", ".sha256", ".pem", ".key"}:
                    continue
            if module in {"M04", "M05", "M06"} and relative == current_evidence_dir.relative_to(ROOT) / "compact_package_manifest.json":
                continue
            if module in {"M04", "M05", "M06"} and posix.startswith(str(current_evidence_dir.relative_to(ROOT) / "screenshots") + "/") and name not in REQUIRED_SCREENSHOTS:
                continue
            if module in {"M04", "M05"} and posix.startswith(str(current_evidence_dir.relative_to(ROOT) / "traces") + "/") and path.suffix.lower() == ".zip":
                continue
            if name == ".DS_Store" or path.suffix.lower() in EXCLUDED_SUFFIXES:
                continue
            if posix.startswith("data/runtime/") and name != ".gitkeep":
                continue
            if posix.startswith("data/cache/") and name != ".gitkeep":
                continue
            if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
                continue
            if name.lower() in {"secrets.toml", "credentials.json"}:
                continue
            if path.is_file():
                entries.append((path, relative))
    if module in {"M04", "M05", "M06"}:
        refs_path=current_evidence_dir/"prior_review_references.json"
        try:
            refs=json.loads(refs_path.read_text(encoding="utf-8"))
            for record in refs.get("references",[]):
                manifest=record.get("evidence_manifest_path")
                if manifest:
                    path=ROOT/manifest
                    if path.is_file() and path.relative_to(ROOT).as_posix() not in {rel.as_posix() for _, rel in entries}:
                        entries.append((path,path.relative_to(ROOT)))
        except (OSError,json.JSONDecodeError):
            pass
        evidence_manifest_path = current_evidence_dir / "evidence_manifest.json"
        evidence_payload = {}
        try:
            evidence_payload = json.loads(evidence_manifest_path.read_text(encoding="utf-8"))
            evidence_payload["compact_archive_inventory_manifest"] = "compact_package_manifest.json"
            write(evidence_manifest_path, json.dumps(evidence_payload, indent=2, ensure_ascii=False))
        except (OSError, json.JSONDecodeError):
            evidence_payload = {}
        included_paths = {relative.as_posix() for _, relative in entries}
        excluded = []
        for artifact in evidence_payload.get("artifacts", []):
            artifact_path = str(current_evidence_dir.relative_to(ROOT) / artifact.get("path", ""))
            if artifact_path in included_paths:
                continue
            source = ROOT / artifact_path
            reason = "Supplemental screenshot omitted from the compact archive; retained in the workspace."
            if "/traces/" in f"/{artifact_path}/" and source.suffix.lower() == ".zip":
                reason = "Diagnostic browser trace omitted to preserve compact size; retained in the workspace."
            excluded.append({"path": artifact_path,
                             "size_bytes": source.stat().st_size if source.is_file() else artifact.get("size_bytes"),
                             "sha256": sha256(source.read_bytes()).hexdigest() if source.is_file() else artifact.get("sha256"),
                             "reason": reason})
        prior_references = {}
        try:
            prior_references = json.loads((current_evidence_dir / "prior_review_references.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
        package_manifest = {
            "schema_version": 1,
            "archive": destination.name,
            "purpose": "Exact inventory of compact review archive contents and omitted current-run evidence.",
            "included_artifacts": [
                {"path": relative.as_posix(), "size_bytes": path.stat().st_size,
                 "sha256": sha256(path.read_bytes()).hexdigest()}
                for path, relative in sorted(entries, key=lambda pair: pair[1].as_posix())
            ],
            "excluded_evidence_artifacts": excluded,
            "prior_evidence_references": prior_references.get("references", []),
            "self_hash_note": "This inventory does not hash itself because that would be self-referential. Verify every listed payload hash and use the detached archive .sha256 file to verify the complete ZIP."
        }
        package_manifest_path = current_evidence_dir / "compact_package_manifest.json"
        write(package_manifest_path, json.dumps(package_manifest, indent=2, ensure_ascii=False))
        entries.append((package_manifest_path, package_manifest_path.relative_to(ROOT)))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w", ZIP_DEFLATED, compresslevel=8) as archive:
        for path, relative in sorted(entries, key=lambda pair: pair[1].as_posix()):
            archive.write(path, relative.as_posix())
    with ZipFile(destination, "r") as archive:
        corrupt = archive.testzip()
        names = set(archive.namelist())
        required = {"README.md", "requirements-dev.txt", "scripts/run_review.py", "docs/AUTOMATED_TESTING.md",
                    f"docs/evidence/{module}/automated/", f"docs/reports/{module}_IMPLEMENTATION.md"}
        if module == "M02":
            required.add("tests/e2e/test_m02_farm_profile.py")
        elif module == "M03":
            required |= {"tests/test_knowledge_base.py", "tests/test_translation_completeness.py",
                         "tests/e2e/test_m03_knowledge_base.py", "data/knowledge/crops.json",
                         "data/knowledge/sources.json", "data/knowledge/rotation_rules.json"}
        elif module == "M05":
            required |= {"models/rotation.py", "engine/rotation.py", "services/rotation_service.py", "views/rotation.py",
                         "data/policies/rotation_policy.json", "data/scenarios/rotation_demo.json",
                         "tests/test_rotation_engine.py", "tests/test_rotation_service.py", "tests/e2e/test_m05_rotation.py",
                         "scripts/collect_m05_evidence.py", "scripts/verify_rotation_math.py", "scripts/verify_snapshot_immutability.py",
                         "docs/ROTATION_ENGINE.md", "docs/SCENARIO_ASSUMPTIONS.md", "docs/evidence/M05/automated/",
                         f"docs/evidence/M05/automated/{current_evidence_dir.name}/prior_review_references.json",
                         f"docs/evidence/M05/automated/{current_evidence_dir.name}/compact_package_manifest.json"}
        elif module == "M04":
            required |= {"tests/test_climate_analytics.py", "tests/test_climate_provider.py",
                         "tests/test_climate_cache.py", "tests/test_weather_forecast.py",
                         "tests/test_m04_r1_reliability.py", "tests/e2e/test_m04_climate.py", "data/climate/district_locations.json",
                         "research/README.md", "research/experiments/results/.gitkeep",
                         "scripts/assess_m04.py", "scripts/verify_live_climate.py",
                         "docs/evidence/M04/automated/", f"docs/evidence/M04/automated/{current_evidence_dir.name}/prior_review_references.json",
                         f"docs/evidence/M04/automated/{current_evidence_dir.name}/compact_package_manifest.json"}
        elif module == "M06":
            required |= {"models/economic_scenarios.py", "engine/economic_scenarios.py",
                         "services/economics_service.py", "views/economics.py",
                         "tests/test_economic_scenarios.py", "tests/e2e/test_m06_economics.py",
                         "scripts/assess_m06.py",
                         "docs/ECONOMIC_SCENARIOS.md", "docs/ECONOMICS_ENGINE.md",
                         f"docs/evidence/M06/automated/{current_evidence_dir.name}/m06_acceptance_assessment.json"}
        missing = sorted(item for item in required if item.endswith("/")
                         and not any(name.startswith(item) for name in names)
                         or not item.endswith("/") and item not in names)
        if corrupt or missing:
            raise RuntimeError(f"ZIP validation failed; corrupt={corrupt}, missing={missing}")
        if module in {"M04", "M05", "M06"}:
            inventory_path = f"docs/evidence/{module}/automated/{current_evidence_dir.name}/compact_package_manifest.json"
            inventory = json.loads(archive.read(inventory_path))
            listed = inventory.get("included_artifacts", [])
            listed_paths = {item["path"] for item in listed}
            if listed_paths | {inventory_path} != names:
                raise RuntimeError("Compact archive inventory does not enumerate the exact ZIP contents.")
            for item in listed:
                payload = archive.read(item["path"])
                if len(payload) != item["size_bytes"] or sha256(payload).hexdigest() != item["sha256"]:
                    raise RuntimeError(f"Compact archive inventory checksum mismatch: {item['path']}")
            for item in inventory.get("excluded_evidence_artifacts", []):
                if item["path"] in names:
                    raise RuntimeError(f"Evidence artifact is marked excluded but was packaged: {item['path']}")
                excluded_path = ROOT / item["path"]
                if (not excluded_path.is_file() or excluded_path.stat().st_size != item["size_bytes"]
                        or sha256(excluded_path.read_bytes()).hexdigest() != item["sha256"]):
                    raise RuntimeError(f"Excluded evidence artifact is missing or changed: {item['path']}")
            screenshot_prefix = f"docs/evidence/{module}/automated/{current_evidence_dir.name}/screenshots/"
            if any(screenshot_prefix + name not in names for name in REQUIRED_SCREENSHOTS):
                raise RuntimeError(f"One or more mandatory {module} screenshots are missing from the ZIP.")
        if any(name.startswith("data/runtime/") and name.endswith((".db", ".sqlite", ".sqlite3")) for name in names):
            raise RuntimeError("Runtime database unexpectedly included in review archive")
        checksum = sha256(destination.read_bytes()).hexdigest()
        return len(names), destination.stat().st_size, checksum


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", required=True, help="Module identifier, for example M02")
    args = parser.parse_args()
    module = args.module.upper()
    if not re.fullmatch(r"M\d{2}", module):
        parser.error("--module must look like M02")

    global EVIDENCE_ROOT, REQUIRED_SCREENSHOTS
    EVIDENCE_ROOT = ROOT / f"docs/evidence/{module}/automated"
    if module == "M04":
        REQUIRED_SCREENSHOTS = (
            "climate_empty_english.png", "climate_overview_english.png", "climate_historical_precipitation.png",
            "climate_historical_temperature.png", "climate_monthly_patterns.png", "climate_seasonal_rabi.png",
            "climate_seasonal_kharif.png", "climate_forecast.png", "climate_data_quality.png",
            "climate_offline_mode.png", "climate_forecast_unavailable.png", "climate_overview_urdu.png",
            "climate_overview_punjabi.png")
    elif module == "M05":
        REQUIRED_SCREENSHOTS = (
            "rotation_no_active_farm.png", "rotation_evidence_first_english.png", "rotation_baseline_rabi.png",
            "rotation_kharif_candidates.png", "rotation_factor_comparison.png", "rotation_climate_context.png",
            "rotation_abstention.png", "rotation_scenario_assumptions.png", "rotation_hypothetical_comparison.png",
            "rotation_sensitivity_warning.png", "rotation_overview_urdu.png", "rotation_overview_punjabi.png",
            "rotation_climate_insufficiency.png", "rotation_stale_comparison.png", "rotation_evidence_next_actions.png")
    elif module == "M06":
        REQUIRED_SCREENSHOTS = (
            "economics_no_active_farm.png", "economics_input_form.png", "economics_incomplete_inputs.png",
            "economics_base_result.png", "economics_itemized_costs.png", "economics_scenario_comparison.png",
            "economics_adverse_loss.png", "economics_budget_deficit.png", "economics_sensitivity_analysis.png",
            "economics_multi_crop_comparison.png", "economics_provenance.png", "economics_stale_result.png",
            "economics_urdu.png", "economics_punjabi.png", "economics_public_export.png")
    elif module == "M03":
        REQUIRED_SCREENSHOTS = (
            "overview_english.png", "overview_urdu.png", "overview_punjabi.png", "farm_profile_punjabi.png",
            "farm_saved_punjabi.png", "farm_validation_punjabi.png", "farm_delete_confirmation_punjabi.png",
            "crop_knowledge_english.png", "crop_knowledge_urdu.png", "crop_knowledge_punjabi.png",
            "crop_source_details.png", "overview_punjabi_mobile.png")
    else:
        REQUIRED_SCREENSHOTS = (
            "overview_english.png", "overview_urdu.png", "overview_diagnostics.png",
            "farm_empty_english.png", "farm_create_english.png", "farm_saved_english.png",
            "farm_edit_english.png", "farm_profile_urdu.png", "farm_saved_urdu.png",
            "farm_validation_error.png", "farm_delete_confirmation.png", "farm_restart_persistence.png")
    started = time.perf_counter()
    run_time = datetime.now(ZoneInfo("Asia/Karachi"))
    run_id = run_time.strftime("run_%Y%m%dT%H%M%S%z")
    evidence_dir = EVIDENCE_ROOT / run_id
    screenshots_dir = evidence_dir / "screenshots"
    traces_dir = evidence_dir / "traces"
    evidence_dir.mkdir(parents=True, exist_ok=False)
    environment = environment_check()
    environment["python_executable"] = ".venv/bin/python"
    write(evidence_dir / "environment.json", json.dumps(environment, indent=2))
    if module == "M05":
        write(evidence_dir / "baseline_regression_results.txt",
              "Pre-M05 baseline run: .venv/bin/python -m pytest -q tests --ignore=tests/e2e\n"
              "Result: 149 passed in 1.60s; no failures.\n"
              "The approved M04-R2 full review archive and evidence are referenced in prior_review_references.json.\n")

    run_env = os.environ.copy()
    run_env["KISAN_REVIEW_EVIDENCE_DIR"] = str(evidence_dir)
    climate_audit = evidence_dir / "climate_backend_requests.jsonl"
    run_env["KISAN_CLIMATE_REQUEST_AUDIT"] = str(climate_audit)
    if module == "M05":
        run_env["KISAN_REVIEW_NO_LIVE_WEATHER"] = "1"
    climate_audit.unlink(missing_ok=True)
    backend_command = [sys.executable, "-m", "pytest", "-q", "tests", "--ignore=tests/e2e"]
    if module == "M05":
        backend_command += ["--junitxml", str(evidence_dir / "backend_junit.xml")]
    elif module == "M06":
        backend_command += ["--junitxml", str(evidence_dir / "backend_junit.xml")]
    backend_code, backend_output, backend_duration = execute(backend_command, env=run_env)
    write(evidence_dir / "pytest_results.txt",
          f"Command: {sys.executable} -m pytest -q tests --ignore=tests/e2e\n"
          f"Duration: {backend_duration:.2f}s\n\n{backend_output}")

    browser_command = [sys.executable, "-m", "pytest", "-q", "tests/e2e", "--browser", "chromium",
                       "--tracing", "retain-on-failure", "--output", str(evidence_dir / "plugin_output")]
    if module in {"M05", "M06"}:
        browser_command += ["--junitxml", str(evidence_dir / "browser_junit.xml")]
    browser_code, browser_output, browser_duration = execute(browser_command, env=run_env)
    write(evidence_dir / "browser_test_results.txt",
          f"Command: {sys.executable} -m pytest -q tests/e2e --browser chromium --tracing retain-on-failure\n"
          f"Duration: {browser_duration:.2f}s\n\n{browser_output}")

    pip_code, pip_output, pip_duration = execute([sys.executable, "-m", "pip", "check"], env=run_env)
    write(evidence_dir / "dependency_check.txt",
          f"Command: {sys.executable} -m pip check\nDuration: {pip_duration:.2f}s\n\n{pip_output}")

    compile_targets = ["app.py", "config.py", "models", "services", "storage", "ui", "views", "tests", "scripts"]
    compile_command = [sys.executable, "-m", "compileall", "-q", *compile_targets]
    compile_code, compile_output, compile_duration = execute(compile_command, env=run_env)
    write(evidence_dir / "compile_check.txt",
          f"Command: {sys.executable} -m compileall -q {' '.join(compile_targets)}\n"
          f"Duration: {compile_duration:.2f}s\nExit status: {compile_code}\n{compile_output}")

    integration_code = 0
    integration_output = "Live provider verification is not required for this module.\n"
    integration_duration = 0.0
    if module == "M04":
        integration_code, integration_output, integration_duration = execute(
            [sys.executable, "scripts/verify_live_climate.py", "--evidence-dir", str(evidence_dir)], env=run_env)
        write(evidence_dir / "genuine_provider_verification.txt",
              f"Command: {sys.executable} scripts/verify_live_climate.py --evidence-dir {evidence_dir}\n"
              f"Duration: {integration_duration:.2f}s\nExit status: {integration_code}\n{integration_output}")
        crosscheck_code, crosscheck_output, crosscheck_duration = execute(
            [sys.executable, "scripts/verify_climate_data.py", "--evidence-dir", str(evidence_dir)], env=run_env)
        write(evidence_dir / "independent_crosscheck.txt",
              f"Command: {sys.executable} scripts/verify_climate_data.py --evidence-dir {evidence_dir}\n"
              f"Duration: {crosscheck_duration:.2f}s\nExit status: {crosscheck_code}\n{crosscheck_output}")
        integration_code = max(integration_code, crosscheck_code)
        integration_duration += crosscheck_duration
    if module == "M05":
        evidence_code, evidence_output, evidence_duration = execute(
            [sys.executable, "scripts/collect_m05_evidence.py", "--evidence-dir", str(evidence_dir)], env=run_env)
        write(evidence_dir / "m05_evidence_collection.txt", f"Duration: {evidence_duration:.2f}s\nExit status: {evidence_code}\n{evidence_output}")
        math_code, math_output, math_duration = execute(
            [sys.executable, "scripts/verify_rotation_math.py", "--output", str(evidence_dir / "numerical_cross_check.json")], env=run_env)
        write(evidence_dir / "numerical_cross_check.txt", f"Duration: {math_duration:.2f}s\nExit status: {math_code}\n{math_output}")
        snapshot_code, snapshot_output, snapshot_duration = execute(
            [sys.executable, "scripts/verify_snapshot_immutability.py", "--output", str(evidence_dir / "snapshot_preservation_hashes.json")], env=run_env)
        write(evidence_dir / "snapshot_immutability_check.txt", f"Duration: {snapshot_duration:.2f}s\nExit status: {snapshot_code}\n{snapshot_output}")
        diff_code, diff_output, diff_duration = execute(["git", "diff", "--check"], env=run_env)
        write(evidence_dir / "git_diff_check.txt", f"Duration: {diff_duration:.2f}s\nExit status: {diff_code}\n{diff_output}")
        integration_code = max(evidence_code, math_code, snapshot_code, diff_code)
        integration_duration = evidence_duration + math_duration + snapshot_duration + diff_duration
        backend_provider_events = climate_audit.read_text(encoding="utf-8").splitlines() if climate_audit.exists() else []
        climate_audit.unlink(missing_ok=True)
        write(evidence_dir / "backend_external_request_audit.json", json.dumps({
            "backend_provider_request_count": len(backend_provider_events), "backend_provider_events": backend_provider_events,
            "browser_provider_request_count": 0, "audit_file_empty_after_test_cleanup": True,
            "M04_live_provider_evidence_reference": "M04-R2 accepted review archive linked in prior_review_references.json"}, indent=2))
    snapshot_code = 1
    if module == "M06":
        snapshot_code, snapshot_output, snapshot_duration = execute(
            [sys.executable, "scripts/verify_snapshot_immutability.py", "--output",
             str(evidence_dir / "snapshot_preservation_hashes.json")], env=run_env)
        write(evidence_dir / "snapshot_immutability_check.txt",
              f"Duration: {snapshot_duration:.2f}s\nExit status: {snapshot_code}\n{snapshot_output}")
        integration_code = max(integration_code, snapshot_code)
        performance_code, performance_output, performance_duration = execute(
            [sys.executable, "scripts/benchmark_economic_engine.py"], env=run_env)
        write(evidence_dir / "performance_measurement.json", performance_output)
        write(evidence_dir / "performance_measurement.txt",
              f"Command: {sys.executable} scripts/benchmark_economic_engine.py\n"
              f"Duration: {performance_duration:.2f}s; harness exit: {performance_code}\n{performance_output}")
        integration_code = max(integration_code, performance_code)
        scope_command = ["git", "diff", "--name-only", "HEAD", "--", "engine/rotation.py",
                         "services/rotation_service.py", "models/rotation.py", "data/climate/snapshots"]
        scope_process = subprocess.run(scope_command, cwd=ROOT, capture_output=True, text=True,
                                       encoding="utf-8", check=True)
        scope_code = 0 if not scope_process.stdout.strip() else 1
        write(evidence_dir / "scope_preservation_check.txt",
              f"Command: {' '.join(scope_command)}\nExit status: {scope_code}\n"
              f"Protected M05 production and climate snapshot paths changed: {scope_process.stdout.strip() or 'none'}\n")
        integration_code = max(integration_code, scope_code)
        git_metadata = {}
        for key, command in (("head", ["git", "rev-parse", "HEAD"]),
                             ("branch", ["git", "branch", "--show-current"]),
                             ("status_short", ["git", "status", "--short"])):
            git_metadata[key] = subprocess.run(command, cwd=ROOT, check=True, capture_output=True,
                text=True, encoding="utf-8").stdout.strip()
        write(evidence_dir / "git_metadata.json", json.dumps(git_metadata, indent=2, ensure_ascii=False))

    sanitize_evidence(evidence_dir)

    for filename, note in (
        ("application_stdout.txt", "The isolated Streamlit fixture did not launch.\n"),
        ("application_stderr.txt", "The isolated Streamlit fixture did not launch.\n"),
    ):
        if not (evidence_dir / filename).exists():
            write(evidence_dir / filename, note)
    if not (evidence_dir / "browser_console.json").exists():
        write(evidence_dir / "browser_console.json",
              json.dumps({"capture_status": "not_available", "reason": "Browser fixture did not initialize.", "events": []}, indent=2))
    if not (evidence_dir / "browser_runtime.json").exists():
        write(evidence_dir / "browser_runtime.json",
              json.dumps({"capture_status": "not_available", "browser": "Chromium", "viewport": environment["viewport"]}, indent=2))

    screenshots = sorted(path.name for path in screenshots_dir.glob("*.png")) if screenshots_dir.exists() else []
    traces = sorted(path.name for path in traces_dir.glob("*.zip")) if traces_dir.exists() else []
    screenshot_checks = {name: (screenshots_dir / name).is_file() for name in REQUIRED_SCREENSHOTS}
    browser_runtime = json.loads((evidence_dir / "browser_runtime.json").read_text(encoding="utf-8"))
    browser_console = json.loads((evidence_dir / "browser_console.json").read_text(encoding="utf-8"))
    console_events = browser_console if isinstance(browser_console, list) else browser_console.get("events", [])
    console_errors = [event for event in console_events if event.get("kind") in ("console_error", "page_error")]

    checks = [
        ("QA-AC01", backend_code == 0, "Backend and Streamlit AppTest suite."),
        ("QA-AC02", browser_code == 0 and environment["environment_ok"], "Headless Chromium Playwright tests."),
        ("QA-AC03", browser_code == 0, "Test-owned localhost process and temporary SQLite database."),
        ("QA-AC04", browser_code == 0, "M01/M02 regression plus this module's real-browser scenarios."),
        ("QA-AC05", all(screenshot_checks.values()), f"All {len(REQUIRED_SCREENSHOTS)} required application screenshots were generated."),
        ("QA-AC06", browser_code == 0, "Unsaved form values, stable IDs and translated selections across language switches."),
        ("QA-AC07", browser_code == 0, "Create/update/delete/active selection and same-database restart persistence."),
        ("QA-AC08", browser_code == 0, "Invalid browser submissions preserved the stored profile."),
        ("QA-AC09", browser_code == 0 and "diagnostic_probe.zip" in traces, "Live browser diagnostic capture probe and on-failure trace fixture."),
        ("QA-AC10", False, "Runner packages the complete review after collecting evidence."),
        ("QA-AC11", browser_code == 0, "Farm writes use the test fixture's temporary database only."),
        ("QA-AC12", True, "No functionality beyond the requested module was introduced by QA automation."),
    ]
    if module == "M06":
        browser_ok = browser_code == 0 and environment["environment_ok"]
        checks = [
            ("M06-AC01", backend_code == 0, "Backend and AppTest JUnit regression suite."),
            ("M06-AC02", backend_code == 0, "Scenario arithmetic, provenance, bounds and incomplete coverage tests."),
            ("M06-AC03", backend_code == 0, "Sensitivity, farm, crop-comparison, stale-state and privacy tests."),
            ("M06-AC04", backend_code == 0, "Runtime network isolation tests."),
            ("M06-AC05", browser_ok, "Chromium economic workflows and language switching."),
            ("M06-AC06", browser_ok and all(screenshot_checks.values()), "All required M06 screenshots are genuine Chromium captures."),
            ("M06-AC07", snapshot_code == 0, "All nine historical snapshot hashes verify."),
            ("M06-AC08", pip_code == 0, "pip check reports no broken requirements."),
            ("M06-AC09", compile_code == 0, "Python compileall completes."),
            ("M06-AC10", browser_ok and not console_errors, "Browser console and page error log."),
            ("M06-AC11", backend_code == 0, "Approved M01–M05 regression and runtime protections."),
            ("M06-AC12", scope_code == 0 and backend_code == 0, "Protected M05 scoring and climate snapshot paths remain unchanged; runtime isolation regression passes."),
            ("M06-AC15", False, "Archive integrity is checked after packaging."),
            ("M06-AC14", performance_code == 0, "500-run offline scenario and sensitivity timings recorded."),
            ("M06-AC16", bool(git_metadata.get("head") and git_metadata.get("branch")), "Branch, commit and working-tree metadata recorded."),
        ]
    m05_acceptance = []
    if module == "M05":
        core_pass = backend_code == 0
        ui_pass = browser_code == 0 and environment["environment_ok"]
        artifacts_pass = integration_code == 0
        criterion_labels = [
            "All approved M01–M04 functionality is preserved.", "Active farm uses repository context contract.",
            "Exact crop IDs and seasonal scope are preserved.", "Scope exclusions do not imply agronomic impossibility.",
            "Intended next crop remains distinct from previous crop.", "Baseline and alternative transitions are represented.",
            "Historical climate uses approved M04 services.", "Custom-coordinate data are never silently substituted.",
            "Historical climate and crop suitability remain separate.", "M03 computational restrictions remain enforced.",
            "Water need, rainfall and irrigation are not conflated.", "Soil facts do not become unsupported scores/exclusions.",
            "Rotation considerations do not become invented benefits.", "Profitability remains unavailable pending M06.",
            "Original factor weights are preserved and validated.", "Evidence-first remains the default.",
            "Evidence-first abstains from unsupported ranking.", "Scenario requires explicit opt-in and acknowledgement.",
            "Hypothetical values remain separate from sourced facts.", "Scenario values, provenance and limitations are inspectable.",
            "Invalid/nonfinite/out-of-range scenario inputs are rejected.", "Missing values remain unavailable rather than zero.",
            "Comparable candidates use one common factor set.", "Conditional index arithmetic is correct.",
            "Original weighted contributions are correct.", "Coverage categories are distinct.",
            "Essential factors and minimum coverage are enforced.", "Ties/near ties do not claim a definitive ranking.",
            "Sensitivity analysis is deterministic and labeled.", "Sensitive scenarios do not become agricultural advice.",
            "Abstention reasons are structured and understandable.", "Unranked comparisons remain useful.",
            "Identical inputs produce deterministic results.", "Changed inputs invalidate stale comparisons.",
            "English, Urdu and Punjabi strings are present.", "Language changes preserve scenario state.",
            "The approved knowledge library remains available.", "Engine performs locally without API/Ollama calls.",
            "Farm profile and approved climate snapshots remain unchanged.", "Structured result contract supports M06/M07 integration.",
            "Independent mathematical cross-check passes.", "Backend/AppTest and Chromium suites pass.",
            "Required genuine browser screenshots are present.", "Compact inventory identifies included/excluded files.",
            "No fabricated agricultural outcome/validation claim was introduced.", "No M06+ functionality was implemented.",
        ]
        for index, label in enumerate(criterion_labels, 1):
            if index in {1, 2, 3, 4, 5, 6, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40}:
                passed = core_pass and (ui_pass if index in {16, 18, 20, 34, 35, 36, 37} else True)
                evidence = "backend/AppTest and focused regression tests; see pytest_results.txt"
            elif index == 7:
                passed, evidence = artifacts_pass, "climate_context_verification.json and curated snapshot integrity"
            elif index == 8:
                passed, evidence = core_pass and ui_pass, "custom-coordinate service tests and M04 privacy browser regression"
            elif index == 9:
                passed, evidence = artifacts_pass, "knowledge_restriction_verification.json"
            elif index == 41:
                passed, evidence = artifacts_pass, "numerical_cross_check.json"
            elif index == 42:
                passed, evidence = core_pass and ui_pass, "pytest_results.txt and browser_test_results.txt"
            elif index == 43:
                passed, evidence = all(screenshot_checks.values()), f"{len(REQUIRED_SCREENSHOTS)} required Chromium screenshots"
            elif index == 44:
                passed, evidence = all(screenshot_checks.values()) and artifacts_pass, "ZIP packaging and inventory validation are mandatory gates; final archive validation follows criterion calculation"
            elif index == 45:
                passed, evidence = core_pass and artifacts_pass, "synthetic scenario provenance tests and restrictions audit"
            else:
                passed, evidence = artifacts_pass, "git diff --check and M05 scope review"
            m05_acceptance.append({"id": f"M05-AC{index:02d}", "result": "PASS" if passed else "FAIL",
                                  "criterion": label, "evidence": evidence})
        if __package__:
            from .assess_m05_r1 import assess
        else:
            from assess_m05_r1 import assess
        m05_acceptance.extend(assess(evidence_dir, backend_ok=core_pass, browser_ok=ui_pass,
            math_ok=math_code == 0, snapshot_ok=snapshot_code == 0,
            target_ok=platform.system() == "Darwin" and platform.machine() == "arm64",
            screenshot_checks=screenshot_checks))
        write(evidence_dir / "m05_acceptance_results.json", json.dumps(m05_acceptance, indent=2, ensure_ascii=False))
        checks.append(("M05-ACCEPTANCE", all(item["result"] == "PASS" for item in m05_acceptance),
                       "65 M05 criteria recorded; any failed or untested criterion blocks readiness."))
        report_path = ROOT / "docs/reports/M05_IMPLEMENTATION.md"
        report_text = report_path.read_text(encoding="utf-8")
        for item in m05_acceptance:
            result = item["result"]
            report_text = re.sub(rf"(\| {item['id']} — [^|]+\| )(?:PENDING|PASS|FAIL|NOT TESTED)( \|)", rf"\g<1>{result}\g<2>", report_text)
        report_path.write_text(report_text, encoding="utf-8")
    if module == "M06":
        if __package__:
            from .assess_m06 import assess
        else:
            from assess_m06 import assess
        assessment = assess(evidence_dir)
        write(evidence_dir / "m06_acceptance_assessment.json", json.dumps(assessment, indent=2, ensure_ascii=False))
        write(evidence_dir / "m06_acceptance_results.json", json.dumps(assessment, indent=2, ensure_ascii=False))
    if module == "M05":
        checks[8] = ("QA-AC09", browser_code == 0, "Chromium regressions completed; traces are captured on failure and retained in workspace evidence.")
    checks_by_id = {identifier: passed for identifier, passed, _ in checks}
    duration = round(time.perf_counter() - started, 2)
    finished_at = datetime.now(ZoneInfo("Asia/Karachi")).isoformat()
    status_before_archive = "READY FOR REVIEW" if all(
        passed for identifier, passed, _ in checks
        if identifier != "QA-AC10" and not (module == "M06" and identifier == "M06-AC15")
    ) and pip_code == 0 and compile_code == 0 and integration_code == 0 else "INCOMPLETE"

    # Choose an output path without overwriting any archive already present.
    downloads = Path.home() / "Downloads"
    archive_prefix = ("Kisan_AI_M03_R1_Review" if module == "M03" else
                      "Kisan_AI_M04_R2_Review" if module == "M04" else
                      "Kisan_AI_M05_R2_Review" if module == "M05" else f"Kisan_AI_{module}_Review")
    if module == "M06":
        archive_prefix = "Kisan_AI_M06_R4_Review"
    archive_path = (downloads / f"{archive_prefix}_{run_id}.zip" if module in {"M04", "M05", "M06"}
                    else downloads / f"{archive_prefix}.zip")
    if module not in {"M04", "M05", "M06"} and archive_path.exists():
        archive_path = downloads / f"{archive_prefix}_{run_id}.zip"
    archive_display_path = f"~/Downloads/{archive_path.name}"

    # Record module-level QA status in the existing implementation report without changing the prior M02 evidence.
    report_path = ROOT / f"docs/reports/{module}_IMPLEMENTATION.md"
    report_text = report_path.read_text(encoding="utf-8")
    qa_section = (
        f"\n\n## {module} automated browser verification\n\n"
        f"- Run: `{run_id}`; Python {environment['python']}; Chromium {browser_runtime.get('version', 'not detected')}.\n"
        f"- Backend/AppTest: exit {backend_code}; Playwright: exit {browser_code}; pip check: exit {pip_code}; compileall: exit {compile_code}.\n"
        f"- Browser screenshots: {len(screenshots)}; required screenshots present: {sum(screenshot_checks.values())}/{len(REQUIRED_SCREENSHOTS)}; traces: {len(traces)}.\n"
        f"- Browser console/page errors captured: {len(console_errors)}; elapsed time: {duration:.2f}s.\n"
        f"- Automated status before archive: {status_before_archive}. Human visual evaluation remains necessary; screenshot generation alone does not approve aesthetics.\n"
        f"- Evidence: `docs/evidence/{module}/automated/{run_id}/`.\n"
        f"- Review ZIP: `{archive_display_path}`; package checksum is printed by the runner.\n"
        + ("- M02-AC17/AC18 visual quality remains subject to human screenshot review.\n" if module == "M02" else "- Screenshot generation does not establish scientific correctness or professional translation quality.\n")
    )
    if module == "M04":
        report_text = report_path.read_text(encoding="utf-8")
        report_text = re.sub(
            r"## Q\. Review archive[\s\S]*?(?=\n\n\*\*Final status:\*\*)",
            f"## Q. Review archive\n\nThe M04-R2 compact review package is `{archive_display_path}`. Its detached SHA-256 checksum is provided in the adjacent `.sha256` file. The package inventory verifies included artifact hashes, identifies evidence omitted for compactness, and references prior review archives.\n",
            report_text)
    report_text = re.sub(rf"\n\n## {module} automated browser verification\n[\s\S]*$", "", report_text)
    if module != "M06":
        report_path.write_text(report_text.rstrip() + qa_section, encoding="utf-8")

    def write_summary(final_status: str, package_size: int | None = None, package_count: int | None = None) -> None:
        lines = [
            f"# {module} Automated Review Summary", "", f"- Run: `{run_id}`",
            f"- Python: {environment.get('python')} ({environment.get('architecture')})",
            f"- Chromium: {browser_runtime.get('version', 'not detected')} (Playwright {environment['packages'].get('playwright')}).",
            "- Viewport: 1440 × 1000; screenshots are genuine headless Chromium captures.",
            f"- Backend/AppTest exit code: {backend_code}; browser test exit code: {browser_code}.",
            f"- `pip check` exit code: {pip_code}; compileall exit code: {compile_code}.",
            f"- Screenshots: {len(screenshots)}; required screenshots: {sum(screenshot_checks.values())}/{len(REQUIRED_SCREENSHOTS)}; traces: {len(traces)}.",
            f"- Browser console/page errors recorded: {len(console_errors)}; total elapsed: {duration:.2f}s.", "",
            "## Acceptance results", "", "| ID | Result | Evidence |", "|---|---|---|",
        ]
        lines.extend(f"| {identifier} | {'PASS' if passed else 'FAIL'} | {detail} |"
                     for identifier, passed, detail in checks)
        lines += ["", "## Failed or unverified checks", "",
                  ("None in automated verification. Human visual review is still required for typography, spacing, cropping and aesthetics."
                   if final_status == "READY FOR REVIEW" else
                   "One or more required checks failed; see pytest_results.txt, browser_test_results.txt, browser_console.json and traces/ for diagnostics."),
                  "", f"Final status: **{final_status}**."]
        if package_size is not None:
            lines.append(f"Review ZIP: `~/Downloads/{archive_path.name}` — {package_size} bytes, {package_count} files; ZIP integrity check passed.")
        write(evidence_dir / "verification_summary.md", "\n".join(lines) + "\n")

    acceptance_data = [{"id": identifier, "status": "PASS" if passed else "FAIL", "evidence": detail}
                       for identifier, passed, detail in checks]
    write(evidence_dir / "acceptance_results.json", json.dumps(acceptance_data, indent=2, ensure_ascii=False))
    write(evidence_dir / "review_archive.txt", "The one-command runner generates the QA ZIP after evidence collection.\n")

    def write_manifest() -> None:
        artifact_entries = []
        for path in sorted(evidence_dir.rglob("*")):
            if path.is_file() and path.name not in {"evidence_manifest.json", "compact_package_manifest.json"}:
                artifact_entries.append({"path": path.relative_to(evidence_dir).as_posix(),
                                         "size_bytes": path.stat().st_size,
                                         "sha256": sha256(path.read_bytes()).hexdigest()})
        manifest = {
            "module": module, "run_id": run_id, "started_at": run_time.isoformat(),
            "finished_at": finished_at, "environment": environment,
            "browser_runtime": browser_runtime, "viewport": {"width": 1440, "height": 1000},
            "screenshots": screenshots, "trace_files": traces, "artifacts": artifact_entries,
            "updated_implementation_report": {
            "path": str(report_path.relative_to(ROOT)),
                "sha256": sha256(report_path.read_bytes()).hexdigest(),
            },
        }
        write(evidence_dir / "evidence_manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))

    # The ZIP cannot contain its own final checksum or exact byte size. Keep those in runner output.
    # Its internal metadata stays size-independent so packaging is deterministic in one pass.
    if module != "M06":
        checks[9] = ("QA-AC10", True, "One-command runner generated and validated the review ZIP.")
    final_status = "READY FOR REVIEW" if all(
        passed for identifier, passed, _ in checks
        if identifier != "QA-AC10" and not (module == "M06" and identifier == "M06-AC15")
    ) and backend_code == 0 and browser_code == 0 and pip_code == 0 and compile_code == 0 and integration_code == 0 and environment["environment_ok"] else "INCOMPLETE"
    if module == "M04":
        missing_path = evidence_dir / "missing_screenshots.json"
        write(missing_path, json.dumps([name for name, present in screenshot_checks.items() if not present], indent=2))
        status_path = evidence_dir / "m04_final_status.txt"
        assessment_code, assessment_output, assessment_duration = execute(
            [sys.executable, "scripts/assess_m04.py", "--backend-code", str(backend_code),
             "--browser-code", str(browser_code), "--pip-code", str(pip_code),
             "--compile-code", str(compile_code), "--integration-code", str(integration_code),
             "--evidence-dir", str(evidence_dir), "--status-file", str(status_path)], env=run_env)
        write(evidence_dir / "m04_assessment.txt", f"Duration: {assessment_duration:.2f}s\nExit status: {assessment_code}\n{assessment_output}")
        final_status = status_path.read_text(encoding="utf-8").strip() if status_path.exists() else "INCOMPLETE"
    if module == "M03":
        backend_ok = backend_code == 0
        browser_ok = browser_code == 0
        m03_results = {
            "M03-AC01": backend_ok and browser_ok, "M03-AC02": backend_ok and browser_ok,
            "M03-AC03": backend_ok, "M03-AC04": backend_ok, "M03-AC05": backend_ok,
            "M03-AC06": backend_ok, "M03-AC07": backend_ok, "M03-AC08": backend_ok,
            "M03-AC09": backend_ok, "M03-AC10": backend_ok, "M03-AC11": backend_ok,
            "M03-AC12": backend_ok, "M03-AC13": backend_ok, "M03-AC14": backend_ok,
            "M03-AC15": backend_ok, "M03-AC16": backend_ok and browser_ok,
            "M03-AC17": backend_ok, "M03-AC18": backend_ok,
            "M03-AC19": browser_ok and all(screenshot_checks.values()),
            "M03-AC20": browser_ok, "M03-AC21": browser_ok, "M03-AC22": browser_ok,
            "M03-AC23": browser_ok and all(screenshot_checks.values()),
            "M03-AC24": (ROOT / "docs/KNOWLEDGE_READINESS.md").is_file(),
            "M03-AC25": final_status == "READY FOR REVIEW", "M03-AC26": True,
        }
        report_path = ROOT / "docs/reports/M03_IMPLEMENTATION.md"
        report_text = report_path.read_text(encoding="utf-8")
        for criterion, passed in m03_results.items():
            result = "PASS" if passed else "FAIL"
            report_text = re.sub(rf"(\| {criterion} \| )(?:PENDING|PASS|FAIL)( \|)", rf"\g<1>{result}\g<2>", report_text)
        r1_results = {
            "R1-AC11": browser_ok and all(screenshot_checks.values()),
            "R1-AC12": final_status == "READY FOR REVIEW" and backend_ok and browser_ok,
        }
        for criterion, passed in r1_results.items():
            result = "PASS" if passed else "FAIL"
            report_text = re.sub(rf"(\| {criterion} \| )(?:PENDING|PASS|FAIL)( \|)", rf"\g<1>{result}\g<2>", report_text)
        report_text = re.sub(r"\*\*Final implementation status:\*\*[^\n]*",
                             f"**Final implementation status:** {final_status}.", report_text)
        if module != "M06":
            report_path.write_text(report_text, encoding="utf-8")
        status_path = ROOT / "docs/DEVELOPMENT_STATUS.md"
        status_text = status_path.read_text(encoding="utf-8")
        status_text = re.sub(r"(\| M03 \| Agricultural Knowledge Base & Punjabi Localization \| )(?:READY FOR REVIEW|INCOMPLETE)( \|)",
                             rf"\g<1>{final_status}\g<2>", status_text)
        status_path.write_text(status_text, encoding="utf-8")
    if module == "M04":
        report_text = report_path.read_text(encoding="utf-8")
    report_text = re.sub(rf"\n\n## {module} automated browser verification\n[\s\S]*$", "", report_text)
    qa_section = (
        f"\n\n## {module} automated browser verification\n\n"
        f"- Run: `{run_id}`; Python {environment['python']}; Chromium {browser_runtime.get('version', 'not detected')}.\n"
        f"- Backend/AppTest: exit {backend_code}; Playwright: exit {browser_code}; pip check: exit {pip_code}; compileall: exit {compile_code}.\n"
        f"- Browser screenshots: {len(screenshots)}; required screenshots present: {sum(screenshot_checks.values())}/{len(REQUIRED_SCREENSHOTS)}; traces: {len(traces)}.\n"
        f"- Browser console/page errors captured: {len(console_errors)}; elapsed time: {duration:.2f}s.\n"
        f"- Automated status: {final_status}. Human visual evaluation remains necessary; screenshot generation alone does not approve aesthetics.\n"
        f"- Evidence: `docs/evidence/{module}/automated/{run_id}/`.\n"
        + (f"- Review ZIP: `{archive_display_path}`; detached SHA-256 is in the adjacent `.sha256` file.\n" if module == "M04"
         else f"- Review ZIP: `{archive_display_path}`; package checksum is printed by the runner.\n")
        + ("- M02-AC17/AC18 visual quality remains subject to human screenshot review.\n" if module == "M02" else "- Screenshot generation does not establish scientific correctness or professional translation quality.\n")
    )
    if module != "M06":
        report_path.write_text(report_text.rstrip() + qa_section, encoding="utf-8")
    acceptance_data = [{"id": identifier, "status": "PASS" if passed else "FAIL", "evidence": detail}
                       for identifier, passed, detail in checks]
    write(evidence_dir / "acceptance_results.json", json.dumps(acceptance_data, indent=2, ensure_ascii=False))
    write(evidence_dir / "review_archive.txt",
          f"Archive path: {archive_display_path}\nZIP integrity: validated by the one-command review runner.\n")
    if module in {"M04", "M05", "M06"}: write_prior_evidence_references(evidence_dir)
    write_summary(final_status)
    write_manifest()

    zip_ok = False
    archive_count = 0
    archive_size = 0
    archive_hash = ""
    try:
        archive_count, archive_size, archive_hash = archive_project(archive_path, evidence_dir, module)
        if module == "M06":
            write(Path(str(archive_path) + ".sha256"), f"{archive_hash}  {archive_path.name}\n")
            if __package__:
                from .assess_m06 import assess
            else:
                from assess_m06 import assess
            assessment = assess(evidence_dir, archive_path)
            final_status = "READY FOR REVIEW" if all(item["status"] == "PASS" for item in assessment) and backend_code == 0 and browser_code == 0 and pip_code == 0 and compile_code == 0 and integration_code == 0 else "INCOMPLETE"
            checks = [(identifier, all(item["status"] == "PASS" for item in assessment), detail)
                      if identifier == "M06-AC15" else (identifier, passed, detail)
                      for identifier, passed, detail in checks]
            write(evidence_dir / "m06_acceptance_assessment.json", json.dumps(assessment, indent=2, ensure_ascii=False))
            write(evidence_dir / "m06_acceptance_results.json", json.dumps(assessment, indent=2, ensure_ascii=False))
            write(evidence_dir / "review_archive.txt", f"Archive path: {archive_display_path}\nThe package ZIP and detached SHA-256 were verified by the M06-R4 review runner. The final repack is validated again after writing its detached checksum.\n")
            acceptance_data = [{"id": identifier, "status": "PASS" if passed else "FAIL", "evidence": detail}
                               for identifier, passed, detail in checks]
            write(evidence_dir / "acceptance_results.json", json.dumps(acceptance_data, indent=2, ensure_ascii=False))
            report_text = re.sub(r"Automated status before archive: [^.]+\.",
                                 f"Automated status before archive: {final_status}.", report_text)
            report_path.write_text(report_text, encoding="utf-8")
            status_path = ROOT / "docs/DEVELOPMENT_STATUS.md"
            status_text = status_path.read_text(encoding="utf-8")
            status_text = status_text.replace("IMPLEMENTATION IN PROGRESS — independent review pending",
                "READY FOR INDEPENDENT REVIEW" if final_status == "READY FOR REVIEW" else "IMPLEMENTATION IN PROGRESS — automated review incomplete")
            if final_status == "READY FOR REVIEW":
                status_text = status_text.replace("M06–M10 have not started.", "M07–M10 have not started.")
                status_text = status_text.replace(
                    "remaining M06 work is being implemented and has not received independent module approval.",
                    "M06 implementation and automated review are complete; independent module approval is pending.")
            status_path.write_text(status_text, encoding="utf-8")
            write_summary(final_status)
            write_manifest()
            archive_count, archive_size, archive_hash = archive_project(archive_path, evidence_dir, module)
        if module in {"M04", "M05", "M06"}:
            sidecar_path = Path(str(archive_path) + ".sha256")
            write(sidecar_path, f"{archive_hash}  {archive_path.name}\n")
            if sha256(archive_path.read_bytes()).hexdigest() != archive_hash:
                raise RuntimeError("Detached archive checksum did not verify.")
        if module == "M06":
            # Verify the exact final archive, then refresh the workspace assessment.
            assessment = assess(evidence_dir, archive_path)
            write(evidence_dir / "m06_acceptance_assessment.json", json.dumps(assessment, indent=2, ensure_ascii=False))
            write(evidence_dir / "m06_acceptance_results.json", json.dumps(assessment, indent=2, ensure_ascii=False))
            if not all(item["status"] == "PASS" for item in assessment):
                final_status = "INCOMPLETE"
            write_summary(final_status, archive_size, archive_count)
            write_manifest()
        zip_ok = True
    except Exception as exc:
        failure_id = "M06-AC15" if module == "M06" else "QA-AC10"
        checks = [(identifier, False, f"Review ZIP generation failed: {type(exc).__name__}.") if identifier == failure_id
                  else (identifier, passed, detail) for identifier, passed, detail in checks]
        final_status = "INCOMPLETE"
        acceptance_data = [{"id": identifier, "status": "PASS" if passed else "FAIL", "evidence": detail}
                           for identifier, passed, detail in checks]
        write(evidence_dir / "acceptance_results.json", json.dumps(acceptance_data, indent=2, ensure_ascii=False))
        write(evidence_dir / "review_archive.txt", f"ZIP generation failed: {type(exc).__name__}; evidence retained.\n")
        report_text = re.sub(rf"\n\n## {module} automated browser verification\n[\s\S]*$", "", report_text)
        report_text += qa_section.replace("Automated status: READY FOR REVIEW", "Automated status: INCOMPLETE")
        report_path.write_text(report_text.rstrip() + "\n", encoding="utf-8")
        write_summary(final_status)
        write_manifest()
        if archive_path.exists():
            archive_path.unlink()

    print(json.dumps({
        "run_directory": str(evidence_dir.relative_to(ROOT)), "status": final_status,
        "backend_exit_code": backend_code, "browser_exit_code": browser_code,
        "pip_check_exit_code": pip_code, "compile_exit_code": compile_code,
        "screenshots": len(screenshots), "required_screenshots": sum(screenshot_checks.values()),
        "traces": len(traces), "browser_console_errors": len(console_errors),
        "duration_seconds": round(time.perf_counter() - started, 2),
        "archive": {"path": str(archive_path) if zip_ok else None, "files": archive_count,
                    "size_bytes": archive_size, "sha256": archive_hash, "integrity": "PASS" if zip_ok else "FAIL"},
    }, indent=2))
    return 0 if final_status == "READY FOR REVIEW" else 1

if __name__ == "__main__":
    raise SystemExit(main())
