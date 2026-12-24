# M06 Economic Intelligence Implementation

Formal architectural approval — M06-R4, 92/100. M06-A/B-R2 approval at 98/100 is retained. See [release approval](RELEASE_APPROVAL_V1.md) and [independent review](../evidence/M06/final_review_run/independent_review.md). Earlier handoff statuses below are historical.

## Scope and status

M06-A/B-R2 is approved at 98/100. This report records the implementation of the remaining scenario, sensitivity, farm-context, crop-comparison, multilingual interface, and export work. This is an implementation handoff; independent final approval is pending.

## Architecture

- `models/economics.py` and `engine/economics.py` remain the approved Decimal contracts and calculation engine.
- `models/economic_scenarios.py` validates scenario adjustments and sensitivity settings.
- `engine/economic_scenarios.py` performs bounded transformations, scenario comparisons, and one-factor-at-a-time calculations by calling the approved engine.
- `services/economics_service.py` provides farm-area checks, comparison gates, dependency fingerprints, warnings, and a separate privacy-reduced export.
- `views/economics.py` renders the Streamlit economics workflow. `ui/economic_translations.py` contains deterministic English, Urdu, and Shahmukhi Punjabi strings.
- M02 farm context is read through `get_active_farm_context`; this module does not write farm profiles. Economic comparison remains distinct from M05 scores and rankings.

## Calculation policy

Scenario adjustments are user-editable and bounded to -100%..+100%; all base adjustments are zero. Demonstration values are adverse -20/-25/+10, base 0/0/0, and favorable +20/+10/-10 for yield/price/cost. The interface requires acknowledgement before applying adverse/favorable assumptions. No probability or prediction interval is calculated. One-factor sensitivity defaults to an explicitly illustrative 10% and changes only one input dimension at a time.

M06-A/B uses exact finite arithmetic in a local 200-digit Decimal context and 50-digit isolated division context. The scenario layer uses a 200-digit isolated transformation context and validates every transformed input against the approved contract. Unsupported results are unavailable with structured reasons; no clamping or silent rounding is used.

## Integration and privacy

Active farm acreage and budget inform the page; cultivated area cannot exceed farm acreage. A profile change, input change, scenario adjustment, sensitivity setting, crop comparison selection, engine version, or associated M05 comparison identity changes the fingerprint. A changed fingerprint clears the result and requires recalculation; language is excluded. The public export uses a dedicated nested allowlist, rejects stale results and non-finite metrics, excludes identifying farm context and private provenance text, and is only produced after explicit user action. Privacy reduction does not guarantee anonymity.

The internal result carries schema/engine versions, base metrics, scenario and sensitivity outputs, farm context, warnings, assumptions, limitations, and current/stale status. It is not sent to Ollama and does not add any M05 profitability score.

## Scenario and synthetic fixture values

The mandatory wheat control remains synthetic: 3.5 acres, 35 maunds/acre, PKR 3,000/maund, PKR 300,000 budget, costs PKR 75,000/acre. Its expected base results are PKR 262,500 cost, 122.5 maunds, PKR 367,500 revenue, PKR 105,000 net, 40% ROI, approximately PKR 2,142.86/maund break-even price, 25 maunds/acre break-even yield, and PKR 37,500 surplus.

Using adverse -20% yield, -25% price, +10% costs yields PKR 288,750 cost, 98 maunds, PKR 220,500 revenue, PKR -68,250 net, and PKR 11,250 surplus. Favorable +20% yield, +10% price, -10% costs yields PKR 236,250 cost, 147 maunds, PKR 485,100 revenue, PKR 248,850 net, and PKR 63,750 surplus. These are deterministic synthetic demonstrations, not agricultural market evidence or forecasts.

## Verification and limitations

Automated evidence, acceptance results, screenshots, traces, actual suite counts, performance timing, snapshot and dependency checks, commit, and archive verification are recorded in the timestamped M06 review run when generated. Missing artifacts are marked NOT TESTED in the acceptance assessment. Screenshots do not constitute independent visual or agricultural validation.

Known boundaries: the interface is a prototype; no market API, probability model, agronomic suitability, crop recommendation, M07 explanation, or persistent economic input storage is included. Scenario uncertainty is represented only through explicit user-selected deterministic assumptions.

## M06-R1 corrective revision

The corrective revision secures the public export boundary with a fixed schema version, controlled metric units and provenance/warning codes, explicit `status="valid"` enforcement, metric availability consistency checks, bounded Decimal parsing and bounded serialization. A caller's `current=True` argument cannot make stale, invalid or superseded results exportable. Private nested values are excluded by the allowlist.

Scenario funding subtraction and negation now run inside the fully isolated local Decimal context. Tests compare complete scenario and sensitivity structures under hostile precision, rounding, exponent, clamp, and trap settings, and verify the caller context is unchanged. The approved M06-A/B implementation is unchanged.

Crop comparison verifies map-key identity, requires at least two complete comparable inputs before identifying a leader, abstains across incompatible acreage/budget/unit or provenance source-type classifications, and retains tie abstention. Sensitivity magnitude must be positive, with negative and positive directions asserted independently.

Farm profile budget and relevant M02 context are included independently in calculation fingerprints. Profile-versioned widget keys refresh farm-derived values after updates; acreage and budget overrides are explicitly identified. Current M05 candidate records are consumed directly, including unranked candidates; stale comparisons are ignored, and standalone analysis remains available without M05.

The M06-R3 assessor maps criteria to exact JUnit identifiers and verifies collection and pass status. Screenshot-state criterion M06-R3-AC04 additionally checks explicit browser guidance assertions, an empty farm repository, distinct screenshot SHA-256 hashes, and each image's recorded hash. Snapshot, scope-preservation, dependency, and archive checksum evidence are inspected directly; missing or skipped requirements remain NOT TESTED. The current review archive uses `Kisan_AI_M06_R3_Review_run_<timestamp>.zip` and a detached SHA-256 file. M06-R4 is a targeted evidence correction; its report and acceptance identifiers use the R4 label.
