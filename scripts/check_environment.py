from __future__ import annotations
import importlib.metadata
import platform
import shutil
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from services.assistant import check_ollama
from storage.database import database_health, initialize_database

DEPENDENCIES = ("streamlit", "pandas", "requests", "plotly", "pytest")

def main() -> int:
    root = Path(__file__).resolve().parents[1]
    disk = shutil.disk_usage(root)
    print(f"Operating system: {platform.platform()}")
    print(f"Architecture: {platform.machine()}")
    print(f"Python: {platform.python_version()}")
    print(f"Virtual environment: {'active' if sys.prefix != sys.base_prefix else 'not active'}")
    print(f"Free disk space: {disk.free / (1024 ** 3):.1f} GiB")
    missing = []
    for package in DEPENDENCIES:
        try:
            print(f"Dependency {package}: {importlib.metadata.version(package)}")
        except importlib.metadata.PackageNotFoundError:
            print(f"Dependency {package}: MISSING")
            missing.append(package)
    try:
        initialize_database(config.DATABASE_PATH)
        db_ok, db_message = database_health(config.DATABASE_PATH)
    except OSError as exc:
        db_ok, db_message = False, f"Initialization failed: {exc}"
    print(f"Database: {'AVAILABLE' if db_ok else 'UNAVAILABLE'} — {db_message}")
    ollama = check_ollama()
    print(f"Ollama server: {'AVAILABLE' if ollama.available else 'UNAVAILABLE'} — {ollama.message}")
    print(f"Selected model ({config.OLLAMA_MODEL}): {'AVAILABLE' if ollama.model_available else 'UNAVAILABLE'}")
    return 1 if missing or not db_ok else 0

if __name__ == "__main__":
    raise SystemExit(main())
