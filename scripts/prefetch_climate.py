"""Fetch the three approved public district references into immutable snapshots."""
from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.climate import district_locations
from services.climate_provider import fetch_power, normalize_power, request_parameters


def main() -> int:
    locations = district_locations()
    out_root = ROOT / "data/climate/snapshots"
    manifest_root = ROOT / "research/data/manifests"
    results = []
    for district_id, location in locations.items():
        snapshot_dir = out_root / district_id
        if (snapshot_dir / "manifest.json").exists():
            raise SystemExit(f"Refusing to overwrite immutable public snapshot for {district_id}; retain it and create a new versioned directory for any refresh.")
        started = time.perf_counter()
        fetched = fetch_power(location["latitude"], location["longitude"])
        records, quality = normalize_power(fetched["payload"], "2006-01-01", "2025-12-31")
        raw_bytes = json.dumps(fetched["payload"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        norm_bytes = json.dumps(records, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        timestamp = fetched["retrieved_at"]
        dataset_id = f"nasa-power-daily-{district_id}-2006-2025-{timestamp[:10]}"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        raw_path = snapshot_dir / "raw_response.json"
        normalized_path = snapshot_dir / "normalized_daily.json"
        raw_path.write_bytes(raw_bytes)
        normalized_path.write_bytes(norm_bytes)
        payload_manifest = {
            "dataset_id": dataset_id, "provider": "NASA POWER", "source_url": fetched["request_url"],
            "endpoint": "https://power.larc.nasa.gov/api/temporal/daily/point", "http_status": fetched["http_status"],
            "retrieved_at": timestamp, "request_parameters": fetched["request_parameters"],
            "request_latency_seconds": round(time.perf_counter() - started, 3), "provider_latency_seconds": fetched["latency_seconds"],
            "provider_metadata": fetched["payload"].get("header", {}), "provider_parameter_metadata": fetched["payload"].get("parameters", {}),
            "requested_coordinates": {"latitude": location["latitude"], "longitude": location["longitude"]},
            "returned_coordinates": (fetched["payload"].get("geometry") or {}).get("coordinates"),
            "reference_location": location, "geographic_applicability": location["applicability_notes"],
            "temporal_coverage_requested": {"start": "2006-01-01", "end": "2025-12-31", "expected_days": quality["expected_day_count"]},
            "temporal_coverage_returned": {"first": records[0]["date"], "last": records[-1]["date"], "daily_record_count": len(records)},
            "units": quality["units"], "quality_summary": quality, "raw_sha256": sha256(raw_bytes).hexdigest(),
            "normalized_sha256": sha256(norm_bytes).hexdigest(), "raw_response_file": "raw_response.json",
            "normalized_file": "normalized_daily.json", "processing_schema_version": 1,
            "provenance_classification": "genuine_provider_observations", "source_revision": "workspace snapshot; uncommitted",
            "data_status": "complete" if quality["missing_dates"] == 0 else "incomplete",
            "transformations": ["Parsed NASA POWER daily JSON", "Converted date IDs to ISO 8601 calendar dates", "Retained provider Celsius and mm/day units", "Mapped provider fill values to null with quality flags", "Did not interpolate or impute"],
        }
        manifest_path = snapshot_dir / "manifest.json"
        manifest_path.write_text(json.dumps(payload_manifest, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        manifest_root.mkdir(parents=True, exist_ok=True)
        (manifest_root / f"{dataset_id}.json").write_text(json.dumps(payload_manifest, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        results.append({"district_id": district_id, "http_status": fetched["http_status"], "latency_seconds": round(time.perf_counter() - started, 3),
                        "expected_days": quality["expected_day_count"], "received": quality["received_date_count"], "missing": quality["missing_dates"],
                        "raw_sha256": payload_manifest["raw_sha256"], "normalized_sha256": payload_manifest["normalized_sha256"], "dataset_id": dataset_id})
        print(json.dumps(results[-1]))
    print("SNAPSHOT_PREFETCH_SUMMARY=" + json.dumps(results))
    return 0 if len(results) == 3 and all(x["http_status"] == 200 for x in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
