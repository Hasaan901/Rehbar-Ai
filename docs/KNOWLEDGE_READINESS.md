# M03-R1 knowledge readiness and M05 use contract

Assessment: 15 December 2026. `READY` means the narrowly described computational use has adequate provenance and matched inputs. `PARTIAL` means only a constrained descriptive use is evidenced. `UNAVAILABLE` means no supported use exists. These labels do not mean a crop is agronomically suitable.

## Per-crop, per-factor readiness

| Crop | Calendar | Temperature | Water | Soil | Rotation |
|---|---|---|---|---|---|
| Wheat | PARTIAL — Punjab variety-specific Nov sowing; no universal harvest window. | UNAVAILABLE — no local stage thresholds. | PARTIAL — PCRWR Lahore ET experiment (421 mm) plus global FAO range; references only. | UNAVAILABLE — no crop-specific local preference entered. | UNAVAILABLE — no proven pair rule. |
| Chickpea | PARTIAL — Punjab 2026 region-specific advice; dates require annual refresh and not all pilot districts are covered. | UNAVAILABLE. | UNAVAILABLE. | UNAVAILABLE — credible local numeric preference not established in this pass. | PARTIAL — PRI describes chickpea/lentil intercropping in September-sown sugarcane, not a six-candidate pair rule. |
| Mustard (group) | PARTIAL — separate AARI Faisalabad mustard row (2021); grouped rapeseed/mustard; no exact harvest date. | UNAVAILABLE. | UNAVAILABLE. | UNAVAILABLE. | PARTIAL — government cluster report describes mustard–maize–mustard patterns in regional clusters; not a recommendation. |
| Rice | PARTIAL — AARI KSK 706 sowing and maturity plus a separate 2025 nursery/transplant plan; activities and cultivars must not be conflated. | UNAVAILABLE — no selected locally applicable full stage profile. | PARTIAL — PCRWR Lahore ET experiment (500 mm) and FAO range, not irrigation demand. | UNAVAILABLE. | PARTIAL — PRI mung catch-crop context in rice–wheat. |
| Maize | PARTIAL — Punjab spring/Kharif dates and grain duration; regional/cultivar adjustments apply. | PARTIAL descriptive only — Punjab manual gives germination and general development optima; not a forecast threshold. | PARTIAL — PCRWR Lahore ET: local 427 mm (1985), hybrid 486 mm (2015–17); global FAO reference retained separately. No irrigation demand inference. | PARTIAL descriptive — manual preference pH 6–7, growth range 6.5–8, drainage/salinity notes; no automatic exclusion. | UNAVAILABLE — no proven candidate-pair benefit/rule. |
| Mung bean | PARTIAL — 2018 production manual provides central and southern Punjab spring/Kharif sowing periods; zone-to-pilot-district mapping unresolved. | PARTIAL descriptive — manual whole-period climate description, not stage-specific or local forecast threshold. | UNAVAILABLE — generic favorable-climate rainfall range is not ETc/effective rainfall/irrigation and is not used as demand. | PARTIAL descriptive — well-drained loam/sandy loam preferred; high salinity, alkalinity and waterlogging described adversely; no pH threshold or hard-coded exclusion. | PARTIAL — published mungbean–wheat cropping pattern and PRI rice–wheat catch-crop context only. |

## Allowed computation by factor

| Factor | Intended use now | Required inputs | Abstain when |
|---|---|---|---|
| Growing windows | Descriptive calendar aggregation only, and only when a published region/variety/activity/year matches. No crop ranking. | Farm district or a defensibly mapped regional zone; season/year; crop activity; variety if source specifies it. | Region/district cannot be matched; annual advisory is stale; sowing/nursery/transplant/maturity are confused; cultivar mismatch; only an unverified generic season assumption exists. |
| Temperature | No computation allowed. Show descriptive source statements only. | A locally applicable threshold for each growth stage and a matching historical metric/time series. | Stage/metric mismatch, no local threshold, or incomplete stage coverage. |
| Water | No candidate scoring or irrigation-demand computation allowed from current catalog. | Local ETc, effective rainfall, soil storage, crop stage/calendar, irrigation method and application efficiency. | Any required input/provenance/semantics are missing. Never subtract rainfall from total crop-water need and label the result irrigation demand. |
| Soil | Preferences may be displayed; do not score or exclude. | Farm measurement with method/depth and agronomist-approved interpretation. | Soil unknown, method/depth missing, or only preference/qualitative adverse condition is available. District is never a soil proxy. |
| Rotation | Descriptive considerations only. | Known preceding crop plus relevant disease and crop-calendar context. | Previous crop is unknown or evidence is general rather than a proven candidate-pair rule. |

`data/knowledge/crops.json` stores a per-crop `computational_use` object for each factor with `allowed`, `use`, `required_inputs`, source IDs and `abstain_when`. Any later code must honor these declarations.

## Proposed M05 evidence-coverage and abstention contract (not implemented)

1. Define required factors and a single common comparable factor set before scoring any candidates. Report the included factors and evidence coverage per candidate.
2. Never replace missing values with zero. Never silently renormalize weights per candidate. If candidates lack a shared required factor, mark them incomparable or abstain from ranking.
3. A provisional model assumption must be visibly labeled as such and separated from sourced agronomic evidence. It cannot be presented as an established crop fact.
4. Abstain if an essential factor is unavailable, stale, geographically/cultivar mismatched, or missing for the user's farm. Return the missing evidence and a plain explanation instead of an order.
5. Do not infer farmer soil from district. Do not treat rain as irrigation, FAO crop-water need as field application, or descriptive optimum temperatures as hard limits.
6. No numerical threshold/weight should ship without agronomist review and an explicit validation plan. This contract does not implement M05.

## Evidence provenance IDs

Full title, organization, URL, year, location, support paraphrase, status and limitations are in `docs/AGRICULTURAL_KNOWLEDGE.md`; machine source metadata is in `data/knowledge/sources.json`.

- `uaf_parc_worldveg_mung_manual_2018`: planting time by northern/central/southern Pakistan zone; climate description; soil; irrigation and rotation context.
- `pcrwr_central_punjab_water_2018`: Lahore lysimeter ET for wheat, rice and local/hybrid maize; not rainfall or irrigation demand.
- `punjab_maize_heis` section 3: maize drainage, pH preference/range and salinity note.
- `punjab_mustard_aari`: distinct Faisalabad mustard entry; catalog no longer borrows TM canola dates for a generic mustard record.
- `pakistan_plan_mustard_cluster`: regional oilseed crop system context and coarse harvest period.
- `fao56_et_method`: ET methodology only, no Punjab crop thresholds.
- `fao_ecocrop_portal`, `fao_gaez_faq`: global descriptors/framework; no values imported to Punjab candidate thresholds.

## Research that remains unresolved

The UAF/PARC/WorldVeg manual's Punjab zones are not a district crosswalk for Sheikhupura, Faisalabad and Bahawalpur. AARI rice nursery, transplanting, sowing and maturity values remain cultivar/activity-specific, so no harvest date is calculated from them. The chickpea advisory is dated 2026 and must be refreshed. Mung manual climate period is not treated as cultivar maturity or harvest date. Local crop-stage temperature for five crops, effective rainfall, irrigation requirement, crop-specific soil preferences for wheat/chickpea/rice/mustard, pH/salinity for mung, and validated rotation pair effects remain unavailable. A field agronomist must decide whether regional-zone mapping or a different district-level evidence standard is acceptable before M05.
