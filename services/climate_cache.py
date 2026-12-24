"""Integrity-checked atomic JSON cache for historical data and forecasts."""
from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
from typing import Any

CACHE_SCHEMA_VERSION = 1


def cache_key(provider: str, endpoint: str, latitude: float, longitude: float, parameters: str,
              start: str, end: str, time_standard: str, processing_schema: int = 1) -> str:
    canonical = {"provider": provider, "endpoint": endpoint, "latitude": format(float(latitude), ".17g"),
                 "longitude": format(float(longitude), ".17g"), "parameters": parameters, "start": start,
                 "end": end, "time_standard": time_standard, "processing_schema": processing_schema}
    return sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def cache_paths(directory: str | Path, key: str) -> tuple[Path, Path]:
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise ValueError("Cache key is malformed.")
    base = Path(directory).expanduser().resolve()
    return base / f"{key}.json", base / f"{key}.manifest.json"


def save_cache(directory: str | Path, key: str, records: list[dict[str, Any]], manifest: dict[str, Any], *,
               raw_payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data_path, manifest_path = cache_paths(directory, key)
    data_path.parent.mkdir(parents=True, exist_ok=True)
    dataset_bytes = json.dumps(records, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    data_digest = sha256(dataset_bytes).hexdigest()
    meta = {**manifest, "cache_key": key, "cache_schema_version": CACHE_SCHEMA_VERSION,
            "normalized_sha256": data_digest, "normalized_record_count": len(records),
            "cached_at": datetime.now(timezone.utc).isoformat(), "raw_payload_sha256":
            (manifest.get("raw_payload_sha256") or sha256(json.dumps(raw_payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()) if raw_payload is not None else manifest.get("raw_payload_sha256")}
    # The verified records and their manifest are one atomically replaced file;
    # interruption cannot strand a new dataset beside the previous manifest.
    manifest_digest = sha256(json.dumps(meta, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    bundle = {"schema_version": CACHE_SCHEMA_VERSION, "normalized_sha256": data_digest,
              "manifest_sha256": manifest_digest,
              "dataset": records, "manifest": meta}
    data_bytes = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    write_atomic(data_path, data_bytes)
    write_atomic(manifest_path, json.dumps(meta, ensure_ascii=False, indent=2, allow_nan=False).encode())
    return meta


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False) as handle:
        tmp = Path(handle.name)
        handle.write(data)
        handle.flush()
    tmp.replace(path)


def load_cache(directory: str | Path, key: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    data_path, meta_path = cache_paths(directory, key)
    bundle = json.loads(data_path.read_text(encoding="utf-8"))
    meta = bundle.get("manifest") or json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("cache_schema_version") != CACHE_SCHEMA_VERSION or bundle.get("schema_version") != CACHE_SCHEMA_VERSION:
        raise ValueError("Unsupported climate cache schema.")
    dataset = bundle.get("dataset")
    data_bytes = json.dumps(dataset, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    if sha256(data_bytes).hexdigest() != meta.get("normalized_sha256") or bundle.get("normalized_sha256") != meta.get("normalized_sha256"):
        raise ValueError("Climate cache integrity check failed.")
    if not isinstance(dataset, list):
        raise ValueError("Climate cache data structure is invalid.")
    manifest_bytes = json.dumps(meta, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if bundle.get("manifest_sha256") != sha256(manifest_bytes).hexdigest():
        raise ValueError("Climate cache manifest integrity check failed.")
    return dataset, meta
