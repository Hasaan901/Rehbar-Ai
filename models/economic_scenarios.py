"""Validated scenario and sensitivity contracts for M06-C."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Mapping

from models.economics import EconomicValidationError, InputProvenance


class ScenarioId(str, Enum):
    ADVERSE = "adverse"
    BASE = "base"
    FAVORABLE = "favorable"


def _percentage(value: object, name: str) -> Decimal:
    if isinstance(value, bool):
        raise EconomicValidationError({name: "Boolean is not a percentage."})
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise EconomicValidationError({name: "Enter a finite percentage."}) from exc
    if not result.is_finite() or result < -100 or result > 100:
        raise EconomicValidationError({name: "Percentage must be finite and between -100% and +100%."})
    if len(result.as_tuple().digits) > 40 or result.adjusted() > 2 or result.as_tuple().exponent < -40:
        raise EconomicValidationError({name: "Percentage exceeds supported numeric bounds."})
    return result


@dataclass(frozen=True)
class ScenarioAdjustment:
    scenario_id: ScenarioId
    yield_adjustment_pct: Decimal
    selling_price_adjustment_pct: Decimal
    production_cost_adjustment_pct: Decimal
    provenance: InputProvenance

    def __post_init__(self) -> None:
        try:
            scenario = ScenarioId(self.scenario_id)
        except (ValueError, TypeError) as exc:
            raise EconomicValidationError({"scenario_id": "Unsupported scenario identifier."}) from exc
        object.__setattr__(self, "scenario_id", scenario)
        for attr in ("yield_adjustment_pct", "selling_price_adjustment_pct", "production_cost_adjustment_pct"):
            object.__setattr__(self, attr, _percentage(getattr(self, attr), attr))
        if not isinstance(self.provenance, InputProvenance):
            raise EconomicValidationError({"provenance": "Validated adjustment provenance is required."})
        if scenario is ScenarioId.BASE and any(getattr(self, field) != 0 for field in (
                "yield_adjustment_pct", "selling_price_adjustment_pct", "production_cost_adjustment_pct")):
            raise EconomicValidationError({"scenario_id": "Base scenario adjustments must all be zero."})


@dataclass(frozen=True)
class ScenarioOutcome:
    scenario_id: ScenarioId
    economic_result: object | None
    adjusted_input: object | None
    available: bool
    reason_code: str | None
    reason: str | None
    assumptions: tuple[str, ...]
    limitations: tuple[str, ...]
    adjustment_provenance: Mapping[str, Any]


@dataclass(frozen=True)
class SensitivitySetting:
    adjustment_pct: Decimal = Decimal("10")

    def __post_init__(self) -> None:
        object.__setattr__(self, "adjustment_pct", _percentage(self.adjustment_pct, "adjustment_pct"))
        if self.adjustment_pct <= 0:
            raise EconomicValidationError({"adjustment_pct": "Sensitivity magnitude must be strictly positive."})
