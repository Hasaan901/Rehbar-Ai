"""Validated, framework-independent M06 economic data contracts."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Mapping

from models.crop_identity import RECOMMENDATION_CROP_IDS

MAX_INPUT_DIGITS = 40
MAX_INPUT_ADJUSTED_EXPONENT = 40
MIN_INPUT_EXPONENT = -40


class EconomicValidationError(ValueError):
    def __init__(self, errors: Mapping[str, str]):
        self.errors = dict(errors)
        super().__init__("; ".join(f"{key}: {value}" for key, value in self.errors.items()))


class ProvenanceType(str, Enum):
    USER_SUPPLIED = "user_supplied"
    SYNTHETIC_DEMO = "synthetic_demo"
    DOCUMENTED_REFERENCE = "documented_reference"


class CostCategory(str, Enum):
    SEED = "seed"
    FERTILIZER = "fertilizer"
    IRRIGATION = "irrigation"
    LAND_PREPARATION = "land_preparation"
    LABOUR = "labour"
    CROP_PROTECTION = "crop_protection"
    HARVESTING = "harvesting"
    TRANSPORTATION = "transportation"
    LAND_RENT = "land_rent"
    OTHER = "other"


class YieldUnit(str, Enum):
    MAUND = "maund"
    KG = "kg"


@dataclass(frozen=True)
class InputProvenance:
    provenance_type: ProvenanceType
    reference_date: date | None = None
    source_reference: str | None = None
    assumptions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        try:
            kind = ProvenanceType(self.provenance_type)
        except (ValueError, TypeError) as exc:
            raise EconomicValidationError({"provenance_type": "Unsupported provenance type."}) from exc
        object.__setattr__(self, "provenance_type", kind)
        if self.reference_date is not None and not isinstance(self.reference_date, date):
            raise EconomicValidationError({"reference_date": "Must be a date or unavailable."})
        if kind is ProvenanceType.DOCUMENTED_REFERENCE and not (isinstance(self.source_reference, str) and self.source_reference.strip()):
            raise EconomicValidationError({"source_reference": "Documented references require a source reference."})
        if self.source_reference is not None and (not isinstance(self.source_reference, str) or not self.source_reference.strip()):
            raise EconomicValidationError({"source_reference": "Must be a nonempty string when supplied."})
        for name in ("assumptions", "limitations"):
            value = getattr(self, name)
            if not isinstance(value, (tuple, list)) or any(not isinstance(item, str) or not item.strip() for item in value):
                raise EconomicValidationError({name: "Must contain nonempty text entries."})
            object.__setattr__(self, name, tuple(value))


def _number(value: Any, field: str, *, optional: bool = False, positive: bool = False) -> Decimal | None:
    if value is None and optional:
        return None
    if isinstance(value, bool):
        raise EconomicValidationError({field: "Boolean is not a numeric value."})
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise EconomicValidationError({field: "Must be a valid decimal number."}) from exc
    if not result.is_finite():
        raise EconomicValidationError({field: "Must be finite."})
    if len(result.as_tuple().digits) > MAX_INPUT_DIGITS or result.adjusted() > MAX_INPUT_ADJUSTED_EXPONENT or result.as_tuple().exponent < MIN_INPUT_EXPONENT:
        raise EconomicValidationError({field: "Exceeds supported numeric precision or magnitude."})
    if result < 0 or (positive and result == 0):
        raise EconomicValidationError({field: "Must be greater than zero." if positive else "Must be nonnegative."})
    return result


@dataclass(frozen=True)
class ProductionCost:
    category: CostCategory
    amount_pkr_per_acre: Decimal
    provenance: InputProvenance

    def __post_init__(self) -> None:
        try:
            category = CostCategory(self.category)
        except (ValueError, TypeError) as exc:
            raise EconomicValidationError({"cost.category": "Unsupported cost category."}) from exc
        object.__setattr__(self, "category", category)
        amount = _number(self.amount_pkr_per_acre, f"cost.{category.value}")
        object.__setattr__(self, "amount_pkr_per_acre", amount)
        if not isinstance(self.provenance, InputProvenance):
            raise EconomicValidationError({f"cost.{category.value}.provenance": "Valid provenance is required."})


@dataclass(frozen=True)
class EconomicInput:
    crop_id: str
    acreage: Decimal
    seasonal_budget_pkr: Decimal | None
    expected_yield_per_acre: Decimal | None
    yield_unit: YieldUnit
    selling_price_pkr_per_yield_unit: Decimal | None
    costs_per_acre: tuple[ProductionCost, ...]
    provenance: InputProvenance

    def __post_init__(self) -> None:
        if self.crop_id not in RECOMMENDATION_CROP_IDS:
            raise EconomicValidationError({"crop_id": "Unsupported crop identifier."})
        object.__setattr__(self, "acreage", _number(self.acreage, "acreage", positive=True))
        for field in ("seasonal_budget_pkr", "expected_yield_per_acre", "selling_price_pkr_per_yield_unit"):
            object.__setattr__(self, field, _number(getattr(self, field), field, optional=True))
        try:
            unit = YieldUnit(self.yield_unit)
        except (ValueError, TypeError) as exc:
            raise EconomicValidationError({"yield_unit": "Supported units are maund and kg."}) from exc
        object.__setattr__(self, "yield_unit", unit)
        if not isinstance(self.costs_per_acre, (tuple, list)) or any(not isinstance(cost, ProductionCost) for cost in self.costs_per_acre):
            raise EconomicValidationError({"costs_per_acre": "Must be a collection of validated cost entries."})
        categories = [cost.category for cost in self.costs_per_acre]
        if len(categories) != len(set(categories)):
            raise EconomicValidationError({"costs_per_acre": "Duplicate cost categories are not allowed."})
        object.__setattr__(self, "costs_per_acre", tuple(self.costs_per_acre))
        if not isinstance(self.provenance, InputProvenance):
            raise EconomicValidationError({"provenance": "Valid provenance is required."})


@dataclass(frozen=True)
class Metric:
    value: Decimal | str | None
    unit: str
    available: bool
    reason_code: str | None = None


@dataclass(frozen=True)
class EconomicResult:
    schema_version: int
    crop_id: str
    acreage: Decimal
    currency: str
    yield_unit: str
    provenance: Mapping[str, Any]
    input_provenance: Mapping[str, Any]
    metrics: Mapping[str, Metric]

    def to_dict(self) -> dict[str, Any]:
        def encode(value: Any) -> Any:
            if isinstance(value, Decimal):
                return format(value, "f")
            if isinstance(value, Enum):
                return value.value
            if isinstance(value, date):
                return value.isoformat()
            if hasattr(value, "__dataclass_fields__"):
                return {key: encode(item) for key, item in asdict(value).items()}
            if isinstance(value, Mapping):
                return {str(key): encode(item) for key, item in value.items()}
            if isinstance(value, (tuple, list)):
                return [encode(item) for item in value]
            return value
        return encode(self)


def provenance_to_dict(provenance: InputProvenance) -> dict[str, Any]:
    return {
        "provenance_type": provenance.provenance_type.value,
        "reference_date": provenance.reference_date.isoformat() if provenance.reference_date else None,
        "source_reference": provenance.source_reference,
        "assumptions": list(provenance.assumptions),
        "limitations": list(provenance.limitations),
    }
