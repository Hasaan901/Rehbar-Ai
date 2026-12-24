"""Small runtime readiness checks used by the overview UI."""
from __future__ import annotations
import platform
import sys

def python_environment_ready() -> tuple[bool, str]:
    """Report whether this is a supported native Apple Silicon Python runtime."""
    implementation = platform.python_implementation()
    machine = platform.machine().lower()
    version = sys.version_info[:2]
    native_arm = machine in {"arm64", "aarch64"}
    supported_version = version >= (3, 11)
    ready = implementation == "CPython" and native_arm and supported_version
    architecture = "ARM64 native" if native_arm else machine
    return ready, f"{implementation} {platform.python_version()} · {architecture}"
