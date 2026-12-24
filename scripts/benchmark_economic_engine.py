"""Small offline timing probe for the deterministic M06 scenario calculations."""
from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.economic_scenarios import demo_adjustments, run_scenarios, run_sensitivity
from models.economic_scenarios import SensitivitySetting
from models.economics import CostCategory, EconomicInput, InputProvenance, ProductionCost, ProvenanceType, YieldUnit


def fixture() -> EconomicInput:
    provenance = InputProvenance(ProvenanceType.SYNTHETIC_DEMO,
        assumptions=("Synthetic benchmark control only.",),
        limitations=("Timing is hardware and environment specific.",))
    amounts = ("8000", "20000", "12000", "7000", "8000", "5000", "10000", "5000", "0", "0")
    costs = tuple(ProductionCost(category, Decimal(amount), provenance)
                  for category, amount in zip(CostCategory, amounts))
    return EconomicInput("wheat", Decimal("3.5"), Decimal("300000"), Decimal("35"),
        YieldUnit.MAUND, Decimal("3000"), costs, provenance)


def main() -> None:
    inputs = fixture()
    adjustments = demo_adjustments(inputs.provenance)
    iterations = 500
    start = time.perf_counter()
    for _ in range(iterations):
        run_scenarios(inputs, adjustments)
    scenario_seconds = time.perf_counter() - start
    start = time.perf_counter()
    for _ in range(iterations):
        run_sensitivity(inputs, SensitivitySetting())
    sensitivity_seconds = time.perf_counter() - start
    print(json.dumps({"fixture": "synthetic wheat control", "iterations_per_operation": iterations,
        "scenario_total_seconds": round(scenario_seconds, 6),
        "scenario_average_milliseconds": round(scenario_seconds * 1000 / iterations, 6),
        "sensitivity_total_seconds": round(sensitivity_seconds, 6),
        "sensitivity_average_milliseconds": round(sensitivity_seconds * 1000 / iterations, 6)}, indent=2))


if __name__ == "__main__":
    main()
