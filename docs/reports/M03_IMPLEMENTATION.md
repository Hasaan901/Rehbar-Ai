# Kisan AI M03 Implementation Report

**Module:** M03 — Agricultural Knowledge Base & Punjabi Localization  
**Date:** 15 December 2026  
**Status:** READY FOR REVIEW; automated checks passed on 15 December 2026. Owner review and approval remain pending.

## A. Executive summary

M03 adds six stable-ID crop records, a source registry, conservative rotation notes, a Streamlit-independent offline loader/validator, a read-only Crop Knowledge Library on the existing Rotation placeholder, and a separately curated Punjabi Shahmukhi interface dictionary. The SQLite schema remains v2. No climate retrieval, ranking, crop-fit scoring, profitability, model inference or M04+ behavior was introduced.

The source review found useful Punjab-specific sowing evidence for wheat, chickpea, mustard, rice and maize. Mungbean's precise local calendar and local temperature/rainfall/soil evidence remain unavailable. FAO ranges are retained for wheat, rice and maize as global rough total crop-water needs only; these are not rainfall or local irrigation values. The catalog is not sufficient for reliable six-crop climate-fit scoring. See [Agricultural Knowledge](../AGRICULTURAL_KNOWLEDGE.md) and [Knowledge Readiness](../KNOWLEDGE_READINESS.md).

## B. Baseline and final regression results

- Before M03 changes: **78 backend/AppTest passed** and **3 browser tests passed** (run on the existing `.venv`, Python 3.13.9 ARM64).
- Final M03 backend/AppTest and Playwright results, dependency check, compilation, screenshots and archive metadata are appended by `scripts/run_review.py --module M03` after execution.

## C–F. Catalog, source coverage and readiness

- Offline files: `data/knowledge/crops.json`, `data/knowledge/sources.json`, and `data/knowledge/rotation_rules.json`.
- Shared crop identity registry: `models/crop_identity.py`; M02 context values `fallow`, `other`, `unknown` stay separate from the six candidates.
- Loader: `services/knowledge_base.py`; no Streamlit dependency, no runtime network access, schema versioned and project-relative.
- Local crop calendar sources: Punjab AARI wheat, chickpea 2026 advisory, grouped rapeseed/mustard AARI, rice AARI/2025 production plan, and Punjab maize manual. PRI sources substantiate descriptive mungbean and intercropping/catch-crop context. Kew records support taxonomy. FAO Table 14 supports global rough crop-water references for wheat/rice/maize only.
- Numeric temperature claims are limited to Punjab maize manual section 2.2 and are not converted to automated thresholds. No local rainfall thresholds or soil compatibility values are present. No estimated harvest dates were invented.
- Readiness: calendar aggregation PARTIAL for five crops, UNAVAILABLE for mungbean; historical temperature PARTIAL only for maize; rainfall UNAVAILABLE for all; water PARTIAL for wheat/rice/maize only as global reference; soil UNAVAILABLE for all; rotation PARTIAL descriptive context for chickpea/rice/mungbean only.
- M05 climate-fit scoring is blocked pending locally applicable agronomic thresholds or an explicit missing-factor abstention design.

## G–H. Punjabi and state preservation

Language codes are `en`, `ur`, `pa`; sidebar display labels are English, اردو and پنجابی. Punjabi strings are kept in `ui/translations_pa.py` and use the existing local Nastaliq-capable font stack with RTL direction. No external font or translation service is needed. Stable navigation IDs, crop IDs and district IDs are not translated in storage. Punjabi wording requires native-speaking farmer review before production claims.

Browser scenarios cover Punjabi Overview, crop library, create/save, translated selectbox state, three-language unsaved draft preservation, validation feedback, delete confirmation/cancel and stored-ID/active-farm invariants. Exact final results and genuine browser screenshots are recorded in the M03 automated evidence directory.

## I. File changes

Created: crop identity registry; three knowledge JSON files; knowledge service/view; Punjabi translations; catalog/localization backend tests; M03 Playwright scenario; agricultural evidence, readiness and glossary documentation; M03 report/evidence. Updated: app language selector; translations, overview, Farm Profile and placeholder view; shared CSS; centralized config; README, architecture, development status, automated testing docs; review runner. No files were deleted. Database schema v2 is unchanged.

## J. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| M03-AC01 | PASS | Baseline/final full regression report below. |
| M03-AC02 | PASS | M02 backend and browser regression in final M03 run. |
| M03-AC03 | PASS | Catalog validator and `test_knowledge_base.py`. |
| M03-AC04 | PASS | Shared registry and farm-profile compatibility test. |
| M03-AC05 | PASS | `docs/AGRICULTURAL_KNOWLEDGE.md`, `data/knowledge/sources.json`. |
| M03-AC06 | PASS | Per-field evidence metadata and source IDs in `crops.json`. |
| M03-AC07 | PASS | Null unsupported values; catalog tests. |
| M03-AC08 | PASS | Evidence status enums and required validation. |
| M03-AC09 | PASS | Structured variety/region-specific sowing windows; readiness matrix. |
| M03-AC10 | PASS | FAO meaning/unit and unavailable irrigation/rain values; unit tests/docs. |
| M03-AC11 | PASS | Soil fields null; no hard restriction inferred. |
| M03-AC12 | PASS | `rotation_rules.json`, descriptive source and scope limits. |
| M03-AC13 | PASS | Framework-independent `KnowledgeBase` loader tests. |
| M03-AC14 | PASS | Deterministic offline loader and zero external calls in M03 browser case. |
| M03-AC15 | PASS | `docs/AGRICULTURAL_KNOWLEDGE.md` claim/source matrix. |
| M03-AC16 | PASS | `pa` language selection and Punjabi dictionary. |
| M03-AC17 | PASS | Translation-key parity test. |
| M03-AC18 | PASS | `docs/PUNJABI_GLOSSARY.md`, crop labels. |
| M03-AC19 | PASS | RTL attributes/CSS and genuine Punjabi screenshots; visual review required. |
| M03-AC20 | PASS | M01/M02 regression tests and screenshots. |
| M03-AC21 | PASS | M03 Playwright draft preservation scenario. |
| M03-AC22 | PASS | Repository assertions verify untranslated stable IDs. |
| M03-AC23 | PASS | Chromium evidence directory, screenshots and browser logs. |
| M03-AC24 | PASS | `docs/KNOWLEDGE_READINESS.md`. |
| M03-AC25 | PASS | Final runner status below. |
| M03-AC26 | PASS | Scope check: no M04+ implementation. |

## K–O. Automated QA, evidence and limitations

Final M03 run: **99 backend/AppTest tests passed**, **4 Chromium browser tests passed**, `pip check` and compilation passed, with **23 screenshots (12 required)**, one trace and zero browser/page errors. The review archive passed ZIP integrity validation and contains 270 files (25,969,440 bytes). SHA-256: `2c0fa89e19b85b1783def46881d37a9c4a37ea5f2b8d06753920fca2617a94bd`. Baseline screenshots/evidence for M01/M02 remain unchanged. Review archive excludes Git metadata, virtual environment, browser binaries, runtime DBs, model weights, caches, secrets and private farmer records.

Limitations include regional/variety differences, 2026-only chickpea dates, absent mungbean dates, incomplete local soil/climate thresholds, non-local FAO water ranges, and Punjabi requiring native-speaker validation. A future climate-fit workflow cannot responsibly rank all candidates from current evidence. Human evaluator and owner review remain required.

**Final implementation status:** READY FOR REVIEW.

## M03-R1 agricultural evidence review (15 December 2026)

### Research outcome and before/after coverage

| Factor | Before R1 | R1 result |
|---|---|---|
| Calendar | Five crops had some windows; mungbean unavailable; harvest evidence sparse. | Mungbean central/southern zone spring and Kharif sowing windows added from UAF/PARC/WorldVeg 2018. AARI Faisalabad mustard sowing row replaces TM canola proxy. Harvest dates remain unavailable unless source/activity supports them. |
| Temperature | Maize only, descriptive. | Mungbean whole-period climate description added with non-computational semantics. Four crops remain unavailable; maize remains descriptive and stage/metric-qualified. |
| Water | FAO global rough ranges for wheat/rice/maize. | PCRWR Lahore experimental ET added: wheat 421, rice 500, maize local 427 and hybrid 486 mm. Kept separate from global FAO ranges and explicitly not rainfall/irrigation demand. No mungbean proxy. |
| Soil | No crop values. | Punjab manual adds maize drainage/pH preference/range and mung manual adds mung loam/drainage and qualitative adverse conditions. Other crop values remain null. |
| Rotation | PRI context only. | Mungbean–wheat published pattern and regional mustard–maize–mustard report context added; no quantified benefit or universal restriction. |

### New research and remaining limits

New primary/institutional source records include the 2018 UAF/PARC/WorldVeg mungbean production manual, 2018 PCRWR central Punjab lysimeter report, Punjab maize manual soil section, and Government of Pakistan rapeseed-mustard cluster report. FAO-56 was reviewed as methodology; ECOCROP/GAEZ were reviewed as global ecological/land-evaluation resources and no thresholds were imported. Search scope and inaccessible/not applicable evidence are recorded in `docs/AGRICULTURAL_KNOWLEDGE.md`.

Mungbean zones are not a crosswalk to Sheikhupura/Faisalabad/Bahawalpur; no district assignment is inferred. Its manual's 60–90-day suitable climate growing-period description is not used as cultivar maturity or a harvest date. The chickpea advisory is 2026-only. Rice sowing, nursery, transplanting and maturity entries stay distinct. Mustard remains the stable grouped application category; its taxonomy is unresolved and canola is not treated as mustard. Local stage-specific temperature, effective rainfall, irrigation demand, most soil preferences and validated candidate-pair rotation effects remain unavailable.

### Validation and future recommendation contract

The offline validator now checks nonempty/unique source IDs and required source metadata, source-backed claim support, source references for sourced and derived values, finite numbers, valid ordered ranges/units, unique/source-linked window IDs, calendar dates, positive durations with applicability notes, rotation evidence, and explicit per-factor computational permission/use/inputs/abstention metadata. Effective-rainfall values are allowed when semantically distinct and source-backed; malformed values are rejected. Targeted negative tests cover malformed claims and future effective-rainfall semantics.

`docs/KNOWLEDGE_READINESS.md` defines factor-by-factor readiness and an M05 proposal: common comparable factor set, explicit coverage, no zero substitution or silent weight redistribution, visibly provisional assumptions, and abstention on missing or mismatched essential evidence. No recommendation engine was implemented.

### R1 corrective acceptance criteria

| Criterion | Result | Evidence/limit |
|---|---|---|
| R1-AC01 | PASS | Added production manual, PCRWR lysimeter report, Punjab maize soil section and Government of Pakistan oilseed cluster report. |
| R1-AC02 | PASS | Mung windows added; unverified district mapping and other missing harvest windows explicitly documented. |
| R1-AC03 | PASS | Mung calendar researched and added at central/southern zone scope; no pilot-district crosswalk claimed. |
| R1-AC04 | PASS | Stable ID retained; named Faisalabad mustard row selected; canola grouping and unresolved taxonomy stated. |
| R1-AC05 | PASS | Mung and maize temperature metrics/growth-stage semantics encoded; unavailable crop values remain null; no thresholds made computational. |
| R1-AC06 | PASS | PCRWR ET separated from FAO total crop-water ranges; neither labeled rainfall nor irrigation demand. |
| R1-AC07 | PASS | Credible mung/maize soil evidence added; remaining crop soil fields stay unavailable. |
| R1-AC08 | PASS | Source-supported rotation contexts added without numeric gains or universal prohibitions. |
| R1-AC09 | PASS | Validator and targeted malformed-catalog tests added; 21 focused knowledge/translation tests passed before full run. |
| R1-AC10 | PASS | Per-crop computational contracts and M05 abstention/readiness documentation added. |
| R1-AC11 | PASS | RTL, LTR range isolation, readable dates, and regional/source limitations added; English, Urdu and Punjabi screenshots were visually reviewed. Some source/scope text remains English in the Punjabi UI; native-speaking review is still needed. |
| R1-AC12 | PASS | Full M03 regression runner result below. |
| R1-AC13 | PASS | No unsupported harvest dates, district mappings, soil inference, canola equivalence, or numerical rotation benefits introduced. |
| R1-AC14 | PASS | No M04 or later functionality implemented. |

## M03 automated browser verification

- Run: `run_20261215T001229+0500`; Python 3.13.9; Chromium 160.0.8195.19.
- Backend/AppTest: exit 0; Playwright: exit 0; pip check: exit 0; compileall: exit 0.
- Browser screenshots: 23; required screenshots present: 12/12; traces: 1.
- Browser console/page errors captured: 0; elapsed time: 33.55s.
- Automated status: READY FOR REVIEW. Human visual evaluation remains necessary; screenshot generation alone does not approve aesthetics.
- Evidence: `docs/evidence/M03/automated/run_20261215T001229+0500/`.
- Review ZIP: `~/Downloads/Kisan_AI_M03_R1_Review_run_20261215T001229+0500.zip`; package checksum is printed by the runner.
- Screenshot generation does not establish scientific correctness or professional translation quality.
