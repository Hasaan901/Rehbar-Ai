#!/usr/bin/env python3
"""Independent hand-calculation and local performance check for M05."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import statistics
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.rotation import analyze_rotation, load_comparison_policy
from models.rotation import FarmContextSnapshot
from services.knowledge_base import load_knowledge_base
from services.rotation_service import load_offline_climate_context, load_demo_scenario


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--iterations", type=int, default=25)
    args = parser.parse_args()
    if args.iterations < 3:
        parser.error("--iterations must be at least 3")
    farm = FarmContextSnapshot("benchmark", "Non-personal fixture", "sheikhupura", "district_default",
        None, None, "3", "rice", None, "rabi", "limited", "loamy", None, 50000)
    climate = load_offline_climate_context(farm, cache_dir=ROOT / "data/cache/m05-empty-cache")
    if not climate.get("available"):
        raise SystemExit("Verified offline district reference snapshot was unavailable.")
    demo = load_demo_scenario()
    assumptions = [{**row, "provenance_type": "synthetic_demo", "rationale": demo["rationale"],
                   "limitations": demo["limitations"]}
                  for row in demo["assumptions"] if row["crop_id"] in {"wheat", "chickpea", "mustard"}]
    kb = load_knowledge_base()
    policy = load_comparison_policy()
    kwargs = dict(intended_crop_id="wheat", knowledge_base=kb, climate_context=climate,
        analysis_mode="hypothetical_scenario", scenario_id=demo["scenario_id"],
        scenario_version=demo["scenario_version"], scenario_assumptions=assumptions,
        assumptions_acknowledged=True, policy=policy)

    weights = policy["weight_map"]
    wheat = {row["factor_id"]: float(row["score"]) for row in assumptions if row["crop_id"] == "wheat"}
    common = [factor for factor in ("climate", "water", "soil", "rotation")
              if all(any(row["crop_id"] == crop and row["factor_id"] == factor and row["score"] is not None
                         for row in assumptions) for crop in ("wheat", "chickpea", "mustard"))]
    expected = sum(weights[factor] * wheat[factor] for factor in common) / sum(weights[factor] for factor in common)
    verified = analyze_rotation(farm, **kwargs)
    observed = next(item["scenario_index"] for item in verified["candidate_results"] if item["crop_id"] == "wheat")
    if abs(expected - observed) > 1e-10 or verified["evaluated_weight_coverage"] != 85:
        raise SystemExit(f"Independent arithmetic mismatch: expected={expected}, observed={observed}")

    engine_ms, climate_ms = [], []
    for _ in range(args.iterations):
        started = time.perf_counter(); analyze_rotation(farm, **kwargs); engine_ms.append((time.perf_counter() - started) * 1000)
        started = time.perf_counter(); load_offline_climate_context(farm, cache_dir=ROOT / "data/cache/m05-empty-cache"); climate_ms.append((time.perf_counter() - started) * 1000)
    report = {
        "module": "M05", "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "Independent weighted arithmetic in this script is compared with the engine result; local wall-clock medians use perf_counter. No network or model inference.",
        "formula": "sum(original_weight * hypothetical_score) / sum(original_weights for common comparable factors)",
        "independent_crosscheck": {"crop_id": "wheat", "factor_ids": common, "weights": {factor: weights[factor] for factor in common},
                                   "scores": {factor: wheat[factor] for factor in common},
                                   "expected_index": expected, "engine_index": observed, "absolute_error": abs(expected - observed),
                                   "coverage_pct": verified["evaluated_weight_coverage"], "status": "PASS"},
        "performance": {"iterations": args.iterations,
                        "scenario_engine_median_ms": round(statistics.median(engine_ms), 3),
                        "scenario_engine_p95_ms": round(sorted(engine_ms)[int(.95 * (len(engine_ms) - 1))], 3),
                        "verified_offline_climate_context_median_ms": round(statistics.median(climate_ms), 3),
                        "network_requests": 0, "model_calls": 0},
        "dataset_identity": climate["dataset_identity"], "dataset_checksum": climate["dataset_checksum"],
        "limitations": ["Performance reflects this local runtime and filesystem only.",
                        "The scenario scores are synthetic preferences and do not show agricultural suitability.",
                        "Historical climate is descriptive context and is not an input to score arithmetic."],
    }
    output = args.output
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
