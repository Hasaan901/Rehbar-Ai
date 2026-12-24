"""Isolated Streamlit process and real Chromium browser fixtures."""
from __future__ import annotations

import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from playwright.sync_api import Browser, BrowserContext, Page

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = Path(os.environ.get("KISAN_REVIEW_EVIDENCE_DIR", ROOT / "docs/evidence/M02/automated/current"))
SCREENSHOTS_DIR = EVIDENCE_DIR / "screenshots"
TRACES_DIR = EVIDENCE_DIR / "traces"


class IsolatedApplication:
    def __init__(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="kisan-m02-qa-")
        self.database_path = Path(self.temp.name) / "isolated.sqlite3"
        self.stdout_path = EVIDENCE_DIR / "application_stdout.txt"
        self.stderr_path = EVIDENCE_DIR / "application_stderr.txt"
        self.stdout_handle = None
        self.stderr_handle = None
        self.process: subprocess.Popen | None = None
        self.port = 0
        self.diagnostics: list[dict] = []
        self.expected_restart_urls: set[str] = set()
        self.browser_info: dict[str, object] = {}
        self.started_at = None
        try:
            self.start()
        except BaseException:
            self.stop()
            self.temp.cleanup()
            raise

    def _available_port(self) -> int:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            return int(listener.getsockname()[1])

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        self.port = self._available_port()
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        self.stdout_handle = self.stdout_path.open("ab")
        self.stderr_handle = self.stderr_path.open("ab")
        environment = os.environ.copy()
        environment["KISAN_DATABASE_PATH"] = str(self.database_path)
        environment["KISAN_CLIMATE_CACHE_DIR"] = str(Path(self.temp.name) / "climate-cache")
        environment.setdefault("KISAN_CLIMATE_REQUEST_AUDIT", str(Path(self.temp.name) / "climate_audit.log"))
        os.environ.setdefault("KISAN_CLIMATE_REQUEST_AUDIT", environment["KISAN_CLIMATE_REQUEST_AUDIT"])
        os.environ.setdefault("KISAN_REVIEW_NO_LIVE_WEATHER", "1")
        os.environ.setdefault("KISAN_REVIEW_EVIDENCE_DIR", str(EVIDENCE_DIR))
        # Refuse locally to prove the app stays usable without Ollama; no external API is contacted.
        environment["OLLAMA_BASE_URL"] = "http://127.0.0.1:1"
        environment["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
        command = [sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
                   "--server.address", "127.0.0.1", "--server.port", str(self.port),
                   "--server.headless", "true", "--browser.gatherUsageStats", "false"]
        self.started_at = time.time()
        self.process = subprocess.Popen(command, cwd=ROOT, env=environment,
                                        stdout=self.stdout_handle, stderr=self.stderr_handle,
                                        start_new_session=True)
        deadline = time.monotonic() + 75
        last_error = "not contacted yet"
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(f"Streamlit exited during startup: {self.process.returncode}")
            try:
                with urlopen(self.url + "/_stcore/health", timeout=1) as response:
                    if response.status == 200 and response.read().decode().strip() == "ok":
                        return
            except (OSError, URLError) as exc:
                last_error = str(exc)
            time.sleep(0.2)
        raise TimeoutError(f"Streamlit readiness timed out after 75 seconds: {last_error}")

    def stop(self) -> None:
        process = self.process
        if process is not None and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=3)
        self.process = None
        for handle in (self.stdout_handle, self.stderr_handle):
            if handle is not None:
                handle.flush()
                handle.close()
        self.stdout_handle = self.stderr_handle = None

    def restart(self) -> None:
        self.expected_restart_urls.add(self.url)
        self.stop()
        self.start()

    def close(self) -> None:
        self.stop()
        self.temp.cleanup()
        (EVIDENCE_DIR / "browser_console.json").write_text(
            json.dumps(self.diagnostics, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (EVIDENCE_DIR / "browser_runtime.json").write_text(
            json.dumps({"browser": "chromium", **self.browser_info,
                        "viewport": {"width": 1440, "height": 1000}}, indent=2), encoding="utf-8"
        )


@pytest.fixture(scope="session")
def application() -> IsolatedApplication:
    app = IsolatedApplication()
    yield app
    app.close()


@pytest.fixture(scope="function")
def page(browser: Browser, application: IsolatedApplication, request) -> Page:
    application.browser_info["version"] = browser.version
    context: BrowserContext = browser.new_context(viewport={"width": 1440, "height": 1000},
                                                   device_scale_factor=1, locale="en-US")
    current = context.new_page()
    test_name = request.node.nodeid.replace("/", "_").replace(":", "_")
    context.tracing.start(screenshots=True, snapshots=True, sources=True, title=test_name)

    def on_console(message):
        expected_restart_disconnect = (
            "net::ERR_CONNECTION_" in message.text
            and current.url.rstrip("/") in {url.rstrip("/") for url in application.expected_restart_urls}
        )
        kind = "expected_restart_disconnect" if expected_restart_disconnect else f"console_{message.type}"
        application.diagnostics.append({"test": test_name, "kind": kind,
                                        "text": message.text, "url": current.url})

    def on_page_error(error):
        application.diagnostics.append({"test": test_name, "kind": "page_error",
                                        "text": str(error), "url": current.url})

    def on_request_failed(request_obj):
        application.diagnostics.append({"test": test_name, "kind": "request_failed",
                                        "text": request_obj.failure or "request failed",
                                        "url": request_obj.url})

    current.on("console", on_console)
    current.on("pageerror", on_page_error)
    current.on("requestfailed", on_request_failed)
    request.node._kisan_page = current
    request.node._kisan_context = context
    request.node._kisan_test_name = test_name
    yield current
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        capture_failure_artifacts(current, context, test_name)
    elif not getattr(request.node, "_kisan_trace_saved", False):
        try:
            context.tracing.stop()
        except Exception:
            pass
    context.close()


def capture_failure_artifacts(page: Page, context: BrowserContext, name: str, *, request=None) -> tuple[Path, Path]:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = name.replace("/", "_").replace(":", "_")
    image = SCREENSHOTS_DIR / f"{safe_name}_failure.png"
    trace = TRACES_DIR / f"{safe_name}.zip"
    page.screenshot(path=str(image), full_page=True, animations="disabled")
    context.tracing.stop(path=str(trace))
    if request is not None:
        request.node._kisan_trace_saved = True
    return image, trace


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
