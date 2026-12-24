# M06-C Scenario and Sensitivity Analysis

`models/economic_scenarios.py` validates scenario identifiers, percentage adjustments, and sensitivity settings. `engine/economic_scenarios.py` transforms validated `EconomicInput` values and calls the approved `engine.economics.calculate_economics` for each output. It contains no network, Streamlit, database, or LLM integration.

The supported scenario IDs are `adverse`, `base`, and `favorable`. Base returns the original input object. Percentages are bounded from -100% through +100%; base adjustments must all equal zero. An adjustment that violates M06-A/B numeric input limits produces `ADJUSTED_INPUT_OUT_OF_RANGE`; values are not clamped or rounded to force acceptance. Missing source values remain missing. Demonstration adjustments are synthetic assumptions, never probabilities or predicted limits.

Default demonstration percentages are adverse yield -20%, price -25%, costs +10%; base all zero; favorable yield +20%, price +10%, costs -10%. The UI requires explicit acknowledgement before running non-base scenario adjustments. Scenario assumptions preserve adjustment provenance. The complete profit range is withheld unless all three scenarios have profit results. Loss and over-budget counts are scenario counts, not probabilities.

Sensitivity evaluates -/+ one configurable percentage for yield, price, and production costs separately, holding the other factors fixed. Its default 10% is an illustrative adjustment. It reuses the deterministic economic engine and reports resulting profit, change from base, and budget-feasibility change. It is distinct from combined scenarios.

Multi-crop comparison requires available net profit and consistent acreage, yield unit, and budget; missing metrics are never treated as zero. Ties are explicit and a leader is omitted. Any leader is only a conditional economic result, not agronomic advice. Farm context comes from the read-only active-profile repository contract. Cultivated acreage cannot exceed the active farm acreage; no profile is changed.

`services/economics_service.py` builds dependency fingerprints, warning codes, comparison outputs, and a dedicated nested allowlist for public export. Public output strips farm identity, coordinates, private input provenance text and fingerprints, rejects stale results, and validates numeric values. This is privacy reduction, not an anonymity guarantee. Export occurs only after an explicit UI action.

Export accepts only a structured result whose status is exactly `valid`, in addition to the current-result check; caller-supplied `current=True` cannot override stale, invalid, or superseded status. It emits a fixed schema version, requires controlled metric-specific units, validates value/availability/reason consistency and bounded numeric serialization, and emits only approved provenance, crop and warning enums. It excludes arbitrary nested data and private input text.

Scenario deltas and additional funding use the scenario engine's fully specified local Decimal context, including negation and subtraction. Caller precision, rounding, exponent limits, traps, flags and clamp settings do not affect scenario or sensitivity outputs. Exact finite monetary values are retained; the approved ratio precision policy remains in force.

Crop comparison validates each map key against its `EconomicInput.crop_id`, requires at least two crops before it can be comparable, requires complete profits and common acreage, budget and yield unit, and prevents comparison across different calculation provenance classes/source-type sets. Ties abstain. A leader is a conditional economic result, not agronomic suitability.

Farm-derived acreage and seasonal budget are visibly distinguished from explicit overrides. The fingerprint includes active profile identity, acreage, budget and relevant farm context separately from economic inputs. Profile-specific widget keys refresh derived values after profile edits or farm switches. A current M05 comparison contributes its structured candidate collection; unranked candidates remain eligible for independent economic analysis, while stale M05 results are ignored. Standalone crop selections remain available without an M05 result.

The Streamlit view is routed as `economics` and uses deterministic English, Urdu, and Shahmukhi Punjabi catalogs. Language is not a calculation dependency. Changed calculation inputs invalidate the stored result; recalculation is explicit. No external market source, forecast probability, or automatic crop recommendation is used.
