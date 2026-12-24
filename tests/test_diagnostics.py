from services import diagnostics


def test_current_native_arm64_python_is_ready():
    ready, detail = diagnostics.python_environment_ready()
    assert ready
    assert "CPython" in detail
    assert "ARM64 native" in detail


def test_non_arm_runtime_is_not_reported_healthy(monkeypatch):
    monkeypatch.setattr(diagnostics.platform, "machine", lambda: "x86_64")
    ready, detail = diagnostics.python_environment_ready()
    assert not ready
    assert "x86_64" in detail
