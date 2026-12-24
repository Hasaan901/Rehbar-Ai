"""Streamlit-independent request and result records for M05 crop comparisons."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any, Mapping


@dataclass(frozen=True)
class FarmContextSnapshot:
    profile_id: str
    farm_name: str
    district_id: str
    location_mode: str
    latitude: str | None
    longitude: str | None
    acreage: str
    previous_crop_id: str
    previous_crop_other: str | None
    next_season: str
    irrigation_access: str
    soil_texture: str
    soil_ph: str | None
    seasonal_budget_pkr: int

    @classmethod
    def from_profile(cls, profile: Any) -> "FarmContextSnapshot":
        return cls(
            profile_id=str(profile.id), farm_name=str(profile.farm_name), district_id=str(profile.district_id),
            location_mode=str(profile.location_mode),
            latitude=None if profile.latitude is None else str(profile.latitude),
            longitude=None if profile.longitude is None else str(profile.longitude),
            acreage=str(profile.acreage), previous_crop_id=str(profile.previous_crop),
            previous_crop_other=profile.previous_crop_other, next_season=str(profile.next_season),
            irrigation_access=str(profile.irrigation_access), soil_texture=str(profile.soil_texture),
            soil_ph=None if profile.soil_ph is None else str(profile.soil_ph),
            seasonal_budget_pkr=int(profile.seasonal_budget_pkr),
        )

    def to_dict(self, *, public: bool = False) -> dict[str, Any]:
        result = asdict(self)
        if public:
            result.pop("profile_id", None)
            result.pop("farm_name", None)
            result.pop("latitude", None)
            result.pop("longitude", None)
        return result


@dataclass(frozen=True)
class RotationRequest:
    farm: FarmContextSnapshot
    intended_crop_id: str | None
    analysis_mode: str
    scenario_id: str | None = None
    scenario_version: str | None = None
    assumptions_acknowledged: bool = False


@dataclass(frozen=True)
class FactorAssessment:
    factor_id: str
    original_weight: float
    score: float | None
    score_status: str
    provenance_type: str
    source_ids: tuple[str, ...] = ()
    assumption_ids: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class RotationResult:
    schema_version: int
    engine_version: str
    comparison_id: str
    input_fingerprint: str
    analysis_mode: str
    ranking_status: str
    ordered_candidates: tuple[str, ...]
    comparable_factor_ids: tuple[str, ...]
    evaluated_weight_coverage: float
    sourced_computational_coverage: float
    hypothetical_coverage: float
    blocking_reason_codes: tuple[str, ...]
    warning_codes: tuple[str, ...]
    candidate_results: tuple[Mapping[str, Any], ...]
