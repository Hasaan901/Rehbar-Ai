"""Machine-readable reproducibility output; independent of Streamlit widgets."""
from __future__ import annotations
from typing import Any
from services.climate_analytics import (annual_summary, monthly_climatology,
                                        precipitation_variability, quality_report,
                                        seasonal_summary)
from models.climate import SeasonWindow


def research_output(dataset: dict[str, Any]) -> dict[str, Any]:
    manifest = dataset.get("manifest", {})
    records = dataset.get("records", [])
    start, end = manifest.get("date_start", "2006-01-01"), manifest.get("date_end", "2025-12-31")
    rabi = SeasonWindow("rabi_reporting",11,1,4,30,"prototype_assumption","Descriptive reporting window, not a crop calendar.")
    kharif = SeasonWindow("kharif_reporting",5,1,10,31,"prototype_assumption","Descriptive reporting window, not a crop calendar.")
    return {"schema_version":1, "dataset_identity":manifest.get("dataset_id"),
            "provenance":{"provider":manifest.get("provider"),"source_url":manifest.get("source_url"),
                          "classification":manifest.get("provenance_classification"),"raw_sha256":manifest.get("raw_payload_sha256"),
                          "normalized_sha256":manifest.get("normalized_sha256"),"retrieved_at":manifest.get("retrieved_at")},
            "geographic_applicability":{"requested_coordinates":manifest.get("requested_coordinates"),
                                         "returned_coordinates":manifest.get("returned_coordinates"),
                                         "location_type":manifest.get("reference_location",{}).get("location_type", "custom_or_unspecified"),
                                         "limitations":manifest.get("geographic_applicability", "Point-based data; not field-wide inference.")},
            "temporal_coverage":{"requested_start":start,"requested_end":end,"record_count":len(records),
                                 "time_standard":manifest.get("time_standard", "LST")},
            "units":manifest.get("units",{}), "quality":quality_report(records,start,end),
            "annual_descriptive_statistics":annual_summary(records),"monthly_climatology":monthly_climatology(records),
            "annual_precipitation_variability":precipitation_variability(records),
            "seasonal_reporting_windows":{"rabi":seasonal_summary(records,rabi),"kharif":seasonal_summary(records,kharif)},
            "evidence_limitations":["Historical exposure is not validated crop suitability.",
                                     "NASA Local Solar Time dates are not Pakistan Standard Time.",
                                     "Prototype seasonal windows are descriptive assumptions.",
                                     "No missing values are imputed."]}
