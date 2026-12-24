"""Offline loader and consistency checks for the source-traceable crop catalog."""
from __future__ import annotations

from datetime import date
import json
import math
from pathlib import Path
from typing import Any

from models.crop_identity import RECOMMENDATION_CROP_IDS

DEFAULT_ROOT = Path(__file__).resolve().parents[1] / "data" / "knowledge"
SCHEMA_VERSION = 1
STATUSES = {"sourced", "derived", "prototype_assumption", "unavailable"}


class KnowledgeBaseError(ValueError):
    """Catalog data is missing, malformed, or inconsistent."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as stream:
            value = json.load(stream)
    except FileNotFoundError as exc:
        raise KnowledgeBaseError(f"Knowledge file not found: {path.name}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise KnowledgeBaseError(f"Could not read valid JSON from {path.name}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        raise KnowledgeBaseError(f"Unsupported or invalid schema version in {path.name}")
    return value


def _contains_value(value: Any) -> bool:
    if isinstance(value, dict):
        return any(_contains_value(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(_contains_value(item) for item in value)
    return value is not None


def _validate_finite_numbers(value: Any, label: str) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        if not math.isfinite(value):
            raise KnowledgeBaseError(f"{label}: numeric values must be finite")
        return
    if isinstance(value, dict):
        for key, child in value.items():
            _validate_finite_numbers(child, f"{label}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _validate_finite_numbers(child, f"{label}[{index}]")


class KnowledgeBase:
    def __init__(self, root: Path | str = DEFAULT_ROOT):
        self.root = Path(root)
        self.sources = _read_json(self.root / "sources.json").get("sources", [])
        self.crops = _read_json(self.root / "crops.json").get("crops", [])
        self.rotation = _read_json(self.root / "rotation_rules.json").get("rules", [])
        self.validate()
        self._crop_by_id = {crop["crop_id"]: crop for crop in self.crops}
        self._source_by_id = {source["source_id"]: source for source in self.sources}

    def validate(self) -> None:
        if not isinstance(self.sources, list) or not isinstance(self.crops, list):
            raise KnowledgeBaseError("Sources and crops must be arrays")
        source_ids = [s.get("source_id") for s in self.sources if isinstance(s, dict)]
        if any(not isinstance(source_id, str) or not source_id.strip() for source_id in source_ids):
            raise KnowledgeBaseError("Source identifiers must be nonempty strings")
        if len(source_ids) != len(set(source_ids)):
            raise KnowledgeBaseError("Duplicate source identifiers")
        for source in self.sources:
            if not isinstance(source, dict):
                raise KnowledgeBaseError("Every source registry entry must be an object")
            for field in ("title", "organization", "url", "accessed_at", "source_type", "geographical_scope", "relevant_section", "applicability_notes"):
                if not isinstance(source.get(field), str) or not source[field].strip():
                    raise KnowledgeBaseError(f"{source.get('source_id')}: source requires nonempty {field}")
            if not source["url"].startswith(("https://", "http://")):
                raise KnowledgeBaseError(f"{source['source_id']}: source URL must be HTTP(S)")
        ids = [c.get("crop_id") for c in self.crops if isinstance(c, dict)]
        if len(ids) != len(set(ids)):
            raise KnowledgeBaseError("Duplicate crop identifiers")
        if set(ids) != set(RECOMMENDATION_CROP_IDS) or len(ids) != 6:
            raise KnowledgeBaseError("Catalog must contain exactly the six approved recommendation crop IDs")
        source_set = set(source_ids)
        for crop in self.crops:
            for field in ("crop_id", "names", "crop_family", "mvp_supported_seasons", "evidence", "growing_windows", "geographical_scope"):
                if field not in crop:
                    raise KnowledgeBaseError(f"{crop.get('crop_id')}: missing required field {field}")
            if set(crop["names"]) != {"en", "ur", "pa", "scientific_name"}:
                raise KnowledgeBaseError(f"{crop['crop_id']}: names must define en, ur, pa, scientific_name")
            required_evidence = {"identity", "crop_family", "mvp_supported_seasons", "growing_windows", "temperature", "water", "soil", "rotation"}
            if not required_evidence <= set(crop["evidence"]):
                raise KnowledgeBaseError(f"{crop['crop_id']}: missing required evidence metadata")
            if not set(crop["mvp_supported_seasons"]) <= {"rabi", "kharif"}:
                raise KnowledgeBaseError(f"{crop['crop_id']}: invalid MVP season identifier")
            for field, evidence in crop["evidence"].items():
                if not isinstance(evidence, dict) or evidence.get("status") not in STATUSES:
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: invalid evidence status")
                refs = evidence.get("source_ids", [])
                if not isinstance(refs, list):
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: source_ids must be a list")
                if any(source_id not in source_set for source_id in refs):
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: invalid source reference")
                if not isinstance(evidence.get("support"), str) or not evidence["support"].strip():
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: evidence needs claim-specific support or a missing-evidence explanation")
                if evidence["status"] == "sourced" and not refs:
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: sourced claim must reference at least one source")
                if evidence["status"] == "derived" and (not evidence.get("transformation") or not refs):
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: derived values need source references and a transformation")
            for field, use in crop.get("computational_use", {}).items():
                if not isinstance(use, dict) or not isinstance(use.get("allowed"), bool):
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: computation permission must be explicit")
                if not isinstance(use.get("use"), str) or not use["use"].strip() or not isinstance(use.get("required_inputs"), list) or not isinstance(use.get("abstain_when"), list):
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: computational contract needs use, required_inputs, and abstain_when")
                if any(source_id not in source_set for source_id in use.get("source_ids", [])):
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: invalid computational source reference")
            _validate_finite_numbers(crop, crop["crop_id"])
            for field in ("temperature", "water", "soil"):
                obj = crop.get(field, {})
                ev = crop["evidence"].get(field, {})
                if _contains_value(obj.get("value")) and ev.get("status") not in {"sourced", "derived", "prototype_assumption"}:
                    raise KnowledgeBaseError(f"{crop['crop_id']}.{field}: value lacks usable evidence status")
                if field == "temperature" and isinstance(obj.get("value"), dict):
                    for key, value in obj["value"].items():
                        if key.endswith("_c") and isinstance(value, list):
                            if len(value) != 2 or value[0] > value[1]:
                                raise KnowledgeBaseError(f"{crop['crop_id']}.temperature.{key}: invalid range")
                        elif key.endswith("_c") and isinstance(value, (int, float)) and value < -100:
                            raise KnowledgeBaseError(f"{crop['crop_id']}.temperature.{key}: invalid temperature")
                if field == "water" and isinstance(obj.get("value"), dict):
                    water_need = obj["value"].get("seasonal_crop_water_need_mm")
                    if water_need is not None and (not isinstance(water_need, dict) or not water_need.get("unit")):
                        raise KnowledgeBaseError(f"{crop['crop_id']}.water: crop-water values need explicit units")
                    if isinstance(water_need, dict):
                        minimum, maximum = water_need.get("min"), water_need.get("max")
                        if not isinstance(minimum, (int, float)) or not isinstance(maximum, (int, float)) or minimum < 0 or minimum > maximum:
                            raise KnowledgeBaseError(f"{crop['crop_id']}.water: invalid crop-water range")
                    rainfall = obj["value"].get("effective_rainfall_mm")
                    if rainfall is not None and (not isinstance(rainfall, dict) or not rainfall.get("measure") or not ev.get("source_ids")):
                        raise KnowledgeBaseError(f"{crop['crop_id']}.water: effective rainfall needs distinct semantics and source provenance")
                if field == "soil" and isinstance(obj.get("value"), dict):
                    ph = obj["value"].get("ph_range")
                    if ph is not None and (len(ph) != 2 or not (0 <= ph[0] < ph[1] <= 14)):
                        raise KnowledgeBaseError(f"{crop['crop_id']}.soil: invalid pH range")
            window_ids = [window.get("window_id") for window in crop["growing_windows"] if isinstance(window, dict)]
            if any(not isinstance(window_id, str) or not window_id.strip() for window_id in window_ids) or len(window_ids) != len(set(window_ids)):
                raise KnowledgeBaseError(f"{crop['crop_id']}: growing-window identifiers must be nonempty and unique")
            for window in crop["growing_windows"]:
                if not isinstance(window, dict):
                    raise KnowledgeBaseError(f"{crop['crop_id']}: growing window must be an object")
                refs = window.get("source_ids", [])
                if not isinstance(refs, list) or any(source_id not in source_set for source_id in refs):
                    raise KnowledgeBaseError(f"{crop['crop_id']}: growing window has invalid source reference")
                if window.get("activity") in {"sowing", "transplanting"} and not refs:
                    raise KnowledgeBaseError(f"{crop['crop_id']}: calendar value must reference a source")
                if window.get("typical_duration_days") is not None:
                    duration = window["typical_duration_days"]
                    _validate_finite_numbers(duration, f"{crop['crop_id']}.growing_window.duration")
                    minimum = duration.get("min") if isinstance(duration, dict) else duration
                    maximum = duration.get("max") if isinstance(duration, dict) else duration
                    if minimum is None or maximum is None or minimum <= 0 or maximum < minimum:
                        raise KnowledgeBaseError(f"{crop['crop_id']}: invalid growing-window duration")
                    if not refs or not isinstance(window.get("variety_assumption"), str) or not window["variety_assumption"].strip():
                        raise KnowledgeBaseError(f"{crop['crop_id']}: duration requires source and applicability note")
                if window.get("mvp_eligible") is True and window.get("season") not in crop["mvp_supported_seasons"]:
                    raise KnowledgeBaseError(f"{crop['crop_id']}: additional window cannot grant MVP eligibility")
                for period in ("sowing", "harvest"):
                    date_range = window.get(period)
                    if date_range:
                        for key in ("start", "end"):
                            try:
                                month, day = date_range[key]
                                date(2000, month, day)
                            except (ValueError, TypeError, KeyError) as exc:
                                raise KnowledgeBaseError(f"{crop['crop_id']}: invalid {period} calendar date") from exc
                        if not window.get("cross_calendar_year") and tuple(date_range["start"]) > tuple(date_range["end"]):
                            raise KnowledgeBaseError(f"{crop['crop_id']}: reversed {period} range")
        crop_set = set(ids)
        for rule in self.rotation:
            if not isinstance(rule, dict):
                raise KnowledgeBaseError("Rotation rule must be an object")
            if rule.get("previous_crop_id") not in crop_set | {"unknown", "other", "fallow"}:
                raise KnowledgeBaseError("Rotation rule has invalid previous crop ID")
            if rule.get("candidate_crop_id") not in crop_set:
                raise KnowledgeBaseError("Rotation rule has invalid candidate crop ID")
            refs = rule.get("source_ids", [])
            if not isinstance(refs, list) or any(source_id not in source_set for source_id in refs):
                raise KnowledgeBaseError("Rotation rule has invalid source reference")
            if rule.get("evidence_status") == "sourced" and not refs:
                raise KnowledgeBaseError("Sourced rotation rule must reference at least one source")
            if not rule.get("applicability_limitations") or not rule.get("description"):
                raise KnowledgeBaseError("Rotation rule needs a description and applicability limitations")

    def list_supported_crops(self, season: str | None = None) -> list[dict[str, Any]]:
        return [c for c in self.crops if season is None or season in c["mvp_supported_seasons"]]

    def get_crop(self, crop_id: str) -> dict[str, Any]:
        try:
            return self._crop_by_id[crop_id]
        except KeyError as exc:
            raise KeyError(f"Unknown recommendation crop ID: {crop_id}") from exc

    def get_growing_windows(self, crop_id: str) -> list[dict[str, Any]]:
        return list(self.get_crop(crop_id)["growing_windows"])

    def get_source(self, source_id: str) -> dict[str, Any]:
        return self._source_by_id[source_id]

    def unavailable_fields(self, crop_id: str) -> list[str]:
        crop = self.get_crop(crop_id)
        return sorted(key for key, value in crop["evidence"].items() if value["status"] == "unavailable")

    def rotation_knowledge(self, previous_crop_id: str | None = None) -> list[dict[str, Any]]:
        if previous_crop_id is None:
            return list(self.rotation)
        return [rule for rule in self.rotation if rule.get("previous_crop_id") == previous_crop_id]


def load_knowledge_base(root: Path | str = DEFAULT_ROOT) -> KnowledgeBase:
    return KnowledgeBase(root)
