"""Deterministic synthetic fixtures validate climate aggregation arithmetic."""
from datetime import date, timedelta

import pytest

from models.climate import SeasonWindow
from services.climate_analytics import (annual_summary, daily_summary, monthly_climatology,
                                        precipitation_variability, quality_report, season_dates,
                                        seasonal_summary)


def rows(start, count, *, rain=1.0, mean_t=20.0, max_t=25.0, min_t=15.0):
    return [{"date": (date.fromisoformat(start)+timedelta(i)).isoformat(), "temperature_mean_c":mean_t,
             "temperature_max_c":max_t,"temperature_min_c":min_t,"precipitation_mm":rain,"quality_flags":[]}
            for i in range(count)]


def test_annual_requires_full_precipitation_period_and_reports_partial_mean():
    data=rows("2024-01-01", 365, rain=2.0)
    data.pop(150)
    result=annual_summary(data)[0]
    assert result["expected_days"] == 366
    assert result["precipitation_total_mm"] is None
    assert result["observed_precipitation_mm"] == 728
    assert result["temperature_mean_c_mean"] == 20
    assert not result["complete"]


def test_monthly_climatology_averages_complete_month_year_totals_not_daily_pool():
    data=rows("2023-01-01",31,rain=1)+rows("2024-01-01",31,rain=3)
    jan=monthly_climatology(data)[0]
    assert jan["average_complete_month_precipitation_mm"] == 62
    assert jan["complete_month_year_count"] == 2
    assert jan["mean_temperature_c"] == 20


def test_monthly_omits_incomplete_month_rain_and_temperature():
    data=rows("2023-02-01",27,rain=1)
    feb=monthly_climatology(data)[1]
    assert feb["average_complete_month_precipitation_mm"] is None
    assert feb["complete_month_year_count"] == 0


def test_quality_distinguishes_zero_rain_from_missing_and_has_leap_index():
    data=rows("2024-02-28",3,rain=0)
    q=quality_report(data,"2024-02-28","2024-03-01")
    assert q["PRECTOTCORR"]["valid_days"] == 3
    assert q["PRECTOTCORR"]["coverage_pct"] == 100
    assert sum(r["precipitation_mm"] for r in daily_summary(data)) == 0
    assert q["dates_with_all_required_variables_valid"] == 3


def test_provider_received_date_count_excludes_dates_inserted_during_normalization():
    data=rows("2024-02-28",1)+rows("2024-03-01",1)
    data[0]["quality_flags"]=[]
    data[1]["quality_flags"]=[]
    result=quality_report(data,"2024-02-28","2024-03-01")
    assert result["T2M"]["expected_days"]==3
    assert result["T2M"]["received_date_count"]==2


def test_period_received_counts_exclude_placeholders_and_track_invalid_received_days():
    from services.climate_analytics import _period_stats

    start = date(2024, 1, 1)
    dates = [start + timedelta(i) for i in range(3)]
    data = {
        dates[0]: rows("2024-01-01", 1)[0],
        dates[1]: {"date": "2024-01-02", "temperature_mean_c": None, "temperature_max_c": None,
                   "temperature_min_c": None, "precipitation_mm": None,
                   "quality_flags": ["T2M:missing_or_fill", "T2M_MAX:missing_or_fill",
                                     "T2M_MIN:missing_or_fill", "PRECTOTCORR:missing_or_fill"]},
        dates[2]: {"date": "2024-01-03", "temperature_mean_c": None, "temperature_max_c": None,
                   "temperature_min_c": None, "precipitation_mm": None,
                   "quality_flags": ["date_missing_from_provider"]},
    }
    stats = _period_stats(dates, data)
    assert stats["expected_days"] == 3
    assert stats["received_days"] == 2  # The sentinel-valued source day was received.
    assert stats["valid_observation_days"] == 1
    assert _period_stats(dates, {dates[0]: data[dates[0]], dates[1]: data[dates[1]]})["received_days"] == 2


def test_received_day_counts_are_exposed_for_annual_monthly_and_seasonal_periods():
    start = date(2024, 1, 1)
    actual = rows("2024-01-01", 1)[0]
    sentinel = {"date": "2024-01-02", "temperature_mean_c": None, "temperature_max_c": None,
                "temperature_min_c": None, "precipitation_mm": None,
                "quality_flags": ["T2M:missing_or_fill"]}
    placeholder = {"date": "2024-01-03", "temperature_mean_c": None, "temperature_max_c": None,
                   "temperature_min_c": None, "precipitation_mm": None,
                   "quality_flags": ["date_missing_from_provider"]}
    data = [actual, sentinel, placeholder]

    year = annual_summary(data)[0]
    january = monthly_climatology(data)[0]
    window = SeasonWindow("three_day_test", 1, 1, 1, 3, "test", "descriptive")
    season = seasonal_summary(data, window)["incomplete_seasons"][0]
    for period in (year, january, season):
        assert period["received_days"] == 2
        assert period["valid_observation_days"] == 1
    assert year["expected_days"] == 366
    assert january["expected_days"] == 31
    assert season["expected_days"] == 3


def test_variability_uses_complete_precip_years_only_and_handles_single_year():
    data=rows("2023-01-01",365,rain=1)+rows("2024-01-01",366,rain=2)
    metric=precipitation_variability(data)
    assert metric["complete_year_count"] == 2
    assert metric["minimum_mm"] == 365
    assert metric["maximum_mm"] == 732
    only=precipitation_variability(rows("2023-01-01",365,rain=0))
    assert only["sample_standard_deviation_mm"] is None
    assert only["coefficient_of_variation_pct"] is None


def test_cross_year_rabi_has_nineteen_complete_periods_and_two_incomplete_boundaries():
    data=[]
    for year in range(2006,2026):
        days=(date(year+1,1,1)-date(year,1,1)).days
        data.extend(rows(f"{year}-01-01",days))
    window=SeasonWindow("rabi",11,1,4,30,"prototype_assumption","descriptive")
    result=seasonal_summary(data,window)
    assert result["valid_season_count"] == 19
    assert result["seasons"][0]["label"] == "2006–2007"
    assert result["seasons"][0]["expected_days"] == 181
    assert len(result["incomplete_seasons"]) == 2


def test_cross_year_includes_leap_day_and_rejects_malformed_window():
    window=SeasonWindow("rabi",11,1,4,30,"prototype_assumption","descriptive")
    dates=season_dates(2019,window)
    assert date(2020,2,29) in dates
    assert len(dates)==182
    with pytest.raises(ValueError):
        season_dates(2023,SeasonWindow("invalid",2,30,3,1,"x","x"))


def test_duplicate_daily_date_is_rejected():
    data=rows("2024-01-01",1)
    with pytest.raises(ValueError):
        daily_summary(data+data)


def test_research_preparation_variants_are_deterministic_and_replay_blocks_future_dates():
    from research.experiments.scripts.prepare_variants import degrade_records, historical_replay
    source=rows("2024-01-01",40)
    variant_a,meta_a=degrade_records(source,missing_rate=.25,seed=19,parameters=("precipitation_mm",))
    variant_b,meta_b=degrade_records(source,missing_rate=.25,seed=19,parameters=("precipitation_mm",))
    assert variant_a==variant_b and meta_a==meta_b
    assert all(row["precipitation_mm"]==1 for row in source)
    replay=historical_replay(source,"2024-01-10")
    assert len(replay)==10 and max(row["date"] for row in replay)=="2024-01-10"
