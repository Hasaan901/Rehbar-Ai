"""Pure descriptive analytics over normalized daily climate records."""
from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from math import isfinite, sqrt
from statistics import mean, median, stdev
from typing import Iterable, Mapping, Any

from models.climate import SeasonWindow

FIELDS = ("temperature_mean_c", "temperature_max_c", "temperature_min_c", "precipitation_mm")


def _records(records: Iterable[Mapping[str, Any]]) -> dict[date, dict[str, Any]]:
    by_date: dict[date, dict[str, Any]] = {}
    for row in records:
        day = date.fromisoformat(str(row["date"]))
        if day in by_date:
            raise ValueError(f"Duplicate normalized daily record: {day.isoformat()}")
        by_date[day] = dict(row)
    return by_date


def _valid(row: Mapping[str, Any], field: str) -> bool:
    value = row.get(field)
    return isinstance(value, (int, float)) and isfinite(float(value))


def _period_stats(days: list[date], data: Mapping[date, Mapping[str, Any]]) -> dict[str, Any]:
    selected = [data[d] for d in days if d in data]
    received = [row for row in selected
                if "date_missing_from_provider" not in (row.get("quality_flags") or [])]
    result: dict[str, Any] = {
        "expected_days": len(days),
        "received_days": len(received),
        "valid_observation_days": sum(any(_valid(row, field) for field in FIELDS) for row in received),
    }
    for field in FIELDS:
        valid = [float(r[field]) for r in selected if _valid(r, field)]
        result[field + "_valid_days"] = len(valid)
        result[field + "_coverage_pct"] = round(100 * len(valid) / len(days), 4) if days else 0.0
        result[field + "_mean"] = round(mean(valid), 4) if valid else None
    precip = [float(r["precipitation_mm"]) for r in selected if _valid(r, "precipitation_mm")]
    result["observed_precipitation_mm"] = round(sum(precip), 4) if precip else None
    result["precipitation_total_mm"] = result["observed_precipitation_mm"] if len(precip) == len(days) else None
    result["temperature_complete"] = all(result[f + "_valid_days"] == len(days) for f in FIELDS[:3])
    result["complete"] = all(result[f + "_valid_days"] == len(days) for f in FIELDS)
    result["first_date"] = days[0].isoformat() if days else None
    result["last_date"] = days[-1].isoformat() if days else None
    return result


def daily_summary(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Copy-safe daily values with explicit missing indicators."""
    out = []
    for day, row in sorted(_records(records).items()):
        values = {field: float(row[field]) if _valid(row, field) else None for field in FIELDS}
        out.append({"date": day.isoformat(), **values,
                    "missing_fields": [field for field in FIELDS if values[field] is None]})
    return out


def annual_summary(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    data = _records(records)
    if not data:
        return []
    output = []
    for year in range(min(d.year for d in data), max(d.year for d in data) + 1):
        days = [date(year, 1, 1) + timedelta(i) for i in range((date(year + 1, 1, 1) - date(year, 1, 1)).days)]
        output.append({"year": year, **_period_stats(days, data)})
    return output


def monthly_climatology(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    data = _records(records)
    if not data:
        return []
    min_year, max_year = min(d.year for d in data), max(d.year for d in data)
    out = []
    for month in range(1, 13):
        totals, temps, maxes, mins = [], [], [], []
        complete_periods = 0
        expected_days = received_days = valid_observation_days = 0
        for year in range(min_year, max_year + 1):
            first, last = date(year, month, 1), date(year, month, monthrange(year, month)[1])
            days = [first + timedelta(i) for i in range((last - first).days + 1)]
            period = _period_stats(days, data)
            expected_days += period["expected_days"]
            received_days += period["received_days"]
            valid_observation_days += period["valid_observation_days"]
            if period["precipitation_mm_valid_days"] == len(days):
                complete_periods += 1
                totals.append(period["precipitation_total_mm"])
            # Temperature climatology uses monthly means of valid daily metrics,
            # while exposing contributing month-years and no imputation.
            present = [data[d] for d in days if d in data]
            for field, bucket in (("temperature_mean_c", temps), ("temperature_max_c", maxes), ("temperature_min_c", mins)):
                vals = [float(r[field]) for r in present if _valid(r, field)]
                if len(vals) == len(days) and vals:
                    bucket.append(mean(vals))
        out.append({"month": month, "expected_days": expected_days, "received_days": received_days,
                    "valid_observation_days": valid_observation_days,
                    "average_complete_month_precipitation_mm": round(mean(totals), 4) if totals else None,
                    "complete_month_year_count": complete_periods,
                    "mean_temperature_c": round(mean(temps), 4) if temps else None,
                    "mean_daily_max_temperature_c": round(mean(maxes), 4) if maxes else None,
                    "mean_daily_min_temperature_c": round(mean(mins), 4) if mins else None,
                    "temperature_complete_month_year_count": min(len(temps), len(maxes), len(mins))})
    return out


def precipitation_variability(records: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    annual = [x["precipitation_total_mm"] for x in annual_summary(records)
              if x["precipitation_mm_valid_days"] == x["expected_days"]]
    if not annual:
        return {"complete_year_count": 0, "median_mm": None, "minimum_mm": None, "maximum_mm": None,
                "sample_standard_deviation_mm": None, "coefficient_of_variation_pct": None, "annual_totals_mm": []}
    sd = stdev(annual) if len(annual) >= 2 else None
    avg = mean(annual)
    return {"complete_year_count": len(annual), "median_mm": median(annual), "minimum_mm": min(annual),
            "maximum_mm": max(annual), "sample_standard_deviation_mm": sd,
            "coefficient_of_variation_pct": (100 * sd / avg if sd is not None and avg > 0 else None),
            "annual_totals_mm": annual}


def season_dates(start_year: int, window: SeasonWindow) -> list[date]:
    try:
        start = date(start_year, window.start_month, window.start_day)
        end_year = start_year + (1 if (window.end_month, window.end_day) < (window.start_month, window.start_day) else 0)
        end = date(end_year, window.end_month, window.end_day)
    except (ValueError, TypeError) as exc:
        raise ValueError("Season window contains an invalid calendar date.") from exc
    if end < start:
        raise ValueError("Season end must not precede its start.")
    return [start + timedelta(i) for i in range((end - start).days + 1)]


def seasonal_summary(records: Iterable[Mapping[str, Any]], window: SeasonWindow) -> dict[str, Any]:
    data = _records(records)
    if not data:
        return {"season_id": window.season_id, "seasons": [], "valid_season_count": 0,
                "incomplete_seasons": [], "evidence_status": window.evidence_status,
                "applicability_notes": window.applicability_notes}
    years = range(min(d.year for d in data) - (1 if (window.end_month, window.end_day) < (window.start_month, window.start_day) else 0), max(d.year for d in data) + 1)
    seasons, incomplete = [], []
    for year in years:
        days = season_dates(year, window)
        stats = _period_stats(days, data)
        label_end = days[-1].year
        row = {"season_id": window.season_id, "season_start_year": year, "season_end_year": label_end,
               "label": f"{year}–{label_end}" if label_end != year else str(year), **stats}
        if stats["complete"]:
            vals = [data[d] for d in days]
            row.update({"highest_daily_max_temperature_c": max(float(r["temperature_max_c"]) for r in vals),
                        "lowest_daily_min_temperature_c": min(float(r["temperature_min_c"]) for r in vals)})
            seasons.append(row)
        else:
            incomplete.append(row)
    return {"season_id": window.season_id, "seasons": seasons, "valid_season_count": len(seasons),
            "incomplete_seasons": incomplete, "evidence_status": window.evidence_status,
            "applicability_notes": window.applicability_notes}


def quality_report(records: Iterable[Mapping[str, Any]], start: str, end: str) -> dict[str, Any]:
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if last < first:
        raise ValueError("End date must be on or after start date.")
    expected = (last - first).days + 1
    data = _records(records)
    expected_dates = {first + timedelta(i) for i in range(expected)}
    out = {}
    for field in FIELDS:
        valid_days = [d for d in data if d in expected_dates and _valid(data[d], field)]
        provider_name = {"temperature_mean_c":"T2M", "temperature_max_c":"T2M_MAX", "temperature_min_c":"T2M_MIN", "precipitation_mm":"PRECTOTCORR"}[field]
        received_dates = [d for d in data if d in expected_dates and "date_missing_from_provider" not in (data[d].get("quality_flags") or [])]
        out[provider_name] = {"normalized_field":field, "expected_days": expected, "received_date_count": len(received_dates),
                      "valid_days": len(valid_days), "missing_or_invalid_days": expected - len(valid_days),
                      "coverage_pct": round(100 * len(valid_days) / expected, 4),
                      "first_available_date": min(valid_days).isoformat() if valid_days else None,
                      "last_available_date": max(valid_days).isoformat() if valid_days else None}
        relevant = []
        for day,row in data.items():
            if day not in expected_dates:
                continue
            flags=row.get("quality_flags") or []
            if any(str(flag).startswith(field + ":") or flag == "temperature_relationship_suspicious" and field.startswith("temperature_") for flag in flags):
                relevant.extend(flags)
        from collections import Counter
        out[provider_name]["quality_flag_counts"] = dict(Counter(relevant))
    out["dates_with_all_required_variables_valid"] = sum(all(_valid(data[d], f) for f in FIELDS) for d in data if d in expected_dates)
    out["complete_years"] = [x["year"] for x in annual_summary([data[d] for d in sorted(expected_dates) if d in data]) if x["complete"]]
    out["incomplete_years"] = [x["year"] for x in annual_summary([data[d] for d in sorted(expected_dates) if d in data]) if not x["complete"]]
    return out
