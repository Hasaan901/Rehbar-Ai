import importlib
from pathlib import Path
import config
from ui.translations import district_names
def test_defaults_and_project_paths():
    assert config.APP_NAME == "Rehbar Ai"
    assert config.APP_VERSION == "0.1.0"
    assert config.OLLAMA_MODEL == "qwen2.5:7b"
    assert config.PROJECT_ROOT.is_dir()
    assert config.CLIMATE_PERIOD == (2006, 2025)
    assert config.SUPPORTED_DISTRICTS == ("Sheikhupura", "Faisalabad", "Bahawalpur")
    assert district_names(config.SUPPORTED_DISTRICTS, "اردو") == (
        "شیخوپورہ", "فیصل آباد", "بہاولپور"
    )
    assert isinstance(config.DATABASE_PATH, Path)

def test_environment_overrides(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("OLLAMA_MODEL", "test-model:latest")
    importlib.reload(config)
    assert config.DATA_DIR == tmp_path / "data"
    assert config.OLLAMA_MODEL == "test-model:latest"
    monkeypatch.undo()
    importlib.reload(config)
