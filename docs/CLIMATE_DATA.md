# M04 Climate data and service contract

## Providers and provenance

- Historical daily series: [NASA POWER Daily API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/), point endpoint https://power.larc.nasa.gov/api/temporal/daily/point.
- Short-range forecast: [Open-Meteo Forecast API](https://open-meteo.com/en/docs), non-commercial public endpoint https://api.open-meteo.com/v1/forecast.
- Approved location points and geographic applicability are recorded in data/climate/district_locations.json.
- Public district snapshots live in data/climate/snapshots/ with original response, normalized records, manifest, SHA-256 digests, retrieval timestamp, request URL and parameters. The normalized records are provider data after parsing only, not synthetic observations.
- NASA POWER response metadata identifies sources MERRA2 and POWER. These point-grid/model products are not direct observations at a farm instrument.
- Open-Meteo attribution is shown with forecast source and retrieval time. Forecasts are not guaranteed rainfall.

## Coordinates and applicability

Sheikhupura uses the published city point (31°42′47″N, 73°58′41″E) from the Deputy Commissioner website. Faisalabad uses the district location point published in the Punjab Urban Unit regional plan (31°25′05.10″N, 73°04′39.27″E). Bahawalpur uses the city point (29.3978°N, 71.6752°E) in the Punjab Urban Unit City Biodiversity Action Plan. Coordinates in code are those points converted to decimal degrees.

These are representative city/district reference points, not district geometric centroids and not the exact locations of all farms. Point-based grid data cannot be generalized to every field in a district. Custom farm coordinates use the existing M02 validated coordinate pair and retain its warning that district membership is unverified.

## NASA POWER daily fields and dates

The exact interval is inclusive 2006-01-01 through 2025-12-31. The calendar index is generated from dates, including leap days (7,305 expected days). Requests specify parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR, community=AG, format=JSON, and time-standard=LST.

NASA response metadata was inspected in the live response:

| Parameter | Provider meaning | Unit | Normalized meaning |
|---|---|---|---|
| T2M | Temperature at 2 meters | C | daily mean temperature °C |
| T2M_MAX | Temperature at 2 meters maximum | C | daily maximum temperature °C |
| T2M_MIN | Temperature at 2 meters minimum | C | daily minimum temperature °C |
| PRECTOTCORR | Precipitation corrected | mm/day | daily corrected precipitation mm |

The provider header declares fill value -999 and time standard LST. No precipitation multiplication/division is applied. Genuine zero precipitation remains zero. NASA LST is a solar-time daily boundary, not Pakistan Standard Time. Open-Meteo uses Asia/Karachi; the two series are not concatenated.

## Parsing, validation, coverage

The provider parser constructs the complete expected date index, orders dates, and represents missing values, non-numeric values, non-finite values, provider fill values and negative precipitation as null with quality flags. Suspicious temperature relationships outside a documented 0.2°C rounding tolerance are flagged and excluded rather than clipped. Out-of-range dates and invalid date identifiers are reported. There is no interpolation or imputation.

Per-variable coverage counts valid expected-date records, not provider dictionary keys. Quality output includes expected/received/valid/missing counts, coverage percentage and first/last valid date. Annual and seasonal precipitation comparisons require every expected daily precipitation value; observed partial sums are separately identified and never extrapolated. Annual temperature means can use partial data only alongside valid-day coverage. Monthly precipitation climatology is the mean of complete month-year totals; temperature month means are calculated for complete month-years. The number of contributing periods is returned.

## Annual, monthly and seasonal aggregation

Annual output distinguishes a mean of daily maximum temperatures from the highest individual daily maximum. Variability calculations use complete annual precipitation periods and return the contributing count, median, min/max, sample standard deviation and coefficient of variation when defined.

Generic demonstration reporting periods are prototype assumptions, not crop calendars:

- Rabi: November 1 through April 30 of the next year.
- Kharif: May 1 through October 31 in the same year.

Window validation handles calendar dates and leap days. The 2006–2025 fixed snapshot has 19 possible complete November–April seasons before missing-data checks; the 2005–2006 and 2025–2026 edge periods are reported incomplete. Counts are calculated from records. M03 crop windows are not treated as complete growing periods, and M03 computational-use restrictions remain authoritative. No crop ranking, fit percentage or suitability score is exposed.

## Cache and offline mode

Runtime caches use deterministic SHA-256 keys over provider/endpoint, exact canonical coordinate floats, parameters, date interval, time standard and processing schema version. Data are JSON; cache entries include normalized SHA-256 and manifest, are atomically replaced, and are validated before use. Historical data persist until explicit refresh; refresh failure retains the previous valid cache. Custom-coordinate data are distinct cache keys and are excluded from review archives.

Offline mode disables provider calls. The three verified public district snapshots can be used offline after checksum verification. No custom coordinate is substituted with a district location without an explicit user selection. Forecast cache is separate from historical records, has a three-hour default freshness policy, and expired forecast dates are omitted.

## Service contract for later research/modules

services.climate exposes location resolution, historical loading, data-quality reporting, annual summaries, monthly climatology, seasonal summaries and forecasts. services.climate_export.research_output returns deterministic JSON-compatible identity, provenance, geographic applicability, coverage, units, completeness, descriptive summaries and limitations. Consumers do not need to inspect Streamlit widgets or scrape chart labels. No suitability metric is included.

## Privacy

Only validated coordinates and weather query parameters are sent to weather providers after an explicit user action. Farm name, UUID, budget, soil and unrelated profile fields are not request parameters. Custom-coordinate submission requires explicit acknowledgement; offline mode prevents external requests.

## Limitations

Historical data represent a gridded/reanalysis point product at provider resolution; the returned coordinates may be snapped to a grid. Reference coordinates do not characterize all district farms. Forecast values change as provider model runs update. A descriptive exposure summary is not agricultural validation. No crop-specific thresholds, local water demand, field soil inference, irrigation schedule, yield forecast or causal climate trend claim is made.
