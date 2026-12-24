# M06 Economic Contracts and Calculation Engine

M06-A/B provides immutable data contracts in `models/economics.py` and pure deterministic calculations in `engine/economics.py`. The engine imports no UI, persistence, network, or model-serving components. Later integrations can provide validated values without changing M05 scoring or treating profitability as agronomic suitability.

## Inputs and units

An `EconomicInput` contains a crop identifier, positive farm acreage, optional nonnegative seasonal budget, optional expected yield per acre, yield unit, optional selling price per yield unit, itemized per-acre costs, and provenance. Supported identifiers are the approved catalog values: `wheat`, `chickpea`, `mustard`, `rice`, `maize`, and `mung_bean`. Currency is PKR. Yield units are `maund` and `kg`; prototype convention is 1 maund = 40 kg. Price is expressed per selected yield unit, so yield and price cannot silently mix units.

All ten cost categories must be explicitly supplied before cost totals are available: seed, fertilizer, irrigation, land preparation, labour, crop protection, harvesting, transportation, land rent, and other. Explicit zero means a known zero/non-applicable amount; an omitted category is unavailable. Duplicate categories are rejected. A budget is never used as a cost estimate.

Provenance is `user_supplied`, `synthetic_demo`, or `documented_reference`. A documented reference requires a nonempty source reference. Provenance carries optional reference date, assumptions, and limitations and is preserved in output. It does not verify the truth of supplied values.

## Validation and missing values

Contracts reject unsupported crops/units, zero or negative acreage, negative numeric inputs, booleans as numbers, malformed/non-finite decimals, duplicate cost categories, and invalid provenance. Zero yield, price, budget, and cost are valid explicit inputs. `None` means unavailable. Each output metric has a value, unit, availability flag, and structured reason code when unavailable; independent calculations remain available when unrelated inputs are missing.

Values are parsed as `Decimal`. Exact finite additions, subtractions, and multiplications use a fully specified local working context: precision 200, `ROUND_HALF_EVEN`, `Emin=-999999`, `Emax=999999`, clamp disabled, and no inherited traps. It sets no global or caller context. Division uses a separate fully specified context with precision 50 and the same rounding and exponent settings; non-terminating ratios are therefore rounded to 50 significant digits. Serialization emits fixed-point decimal strings.

The 200 digit working precision exceeds the maximum exact intermediate requirement: each accepted input has at most 40 coefficient digits, and the deepest multiplication chain has three economic operands (at most 120 significant digits). Addition/subtraction aligns values across accepted exponents and intermediate products; the bounds span fewer than 200 decimal places even at the calculation extremes. This preserves the 1e-40 residual when subtracting 1e40 from 1e40 + 1e-40. Inputs are limited to 40 significant digits, adjusted exponent at most 40, and exponent at least -40. These are software safety limits, not agronomic thresholds. Inputs outside them are rejected with `EconomicValidationError`, never clamped. Small accepted positive values remain nonzero.

The result preserves the overall input provenance and provenance for each supplied cost category, including dates, references, assumptions, and limitations. `calculation_classification` is a single provenance type only when all inputs match; otherwise it is `mixed_source` and `source_types` enumerates the contributors. A mixed result is not classified wholesale as documented evidence. `EconomicResult.to_dict()` and `export_economic_result()` are structured internal serialization only; they are not anonymized or privacy-reduced public exports.

## Outputs and formulas

`EconomicResult` includes schema version, crop, acreage, PKR currency, yield unit, provenance, and individually available metrics: production cost per acre and total production cost; expected and total production (including kg); gross revenue per acre and total; net profit/loss per acre and total; ROI; break-even price and yield; budget balance and feasibility.

- Total cost = complete per-acre itemized cost sum × acreage.
- Total production = yield per acre × acreage.
- Revenue = production × price per yield unit.
- Net = revenue − cost; ROI (%) = net ÷ total cost × 100.
- Break-even price = total cost ÷ total production.
- Break-even yield per acre = per-acre cost ÷ selling price.
- Budget balance = seasonal budget − total cost; status is `within_budget`, `exact_budget`, or `over_budget`.

Undefined or unavailable denominators return unavailable metrics with dependency-specific reason codes. ROI distinguishes unavailable production cost, unavailable net profit, and zero production cost. Break-even price distinguishes unavailable cost, unavailable yield, and zero total production. Break-even yield distinguishes unavailable cost, unavailable selling price, and zero selling price. Zero yield with a known price produces zero revenue and a loss equal to cost.

## Synthetic control fixture

The automated control case is explicitly synthetic, not a real market reference: 3.5 acres of wheat, 35 maunds/acre, PKR 3,000/maund, PKR 300,000 budget, and itemized per-acre costs totaling PKR 75,000. Expected results are PKR 262,500 total cost, 122.5 maunds (4,900 kg), PKR 367,500 revenue, PKR 105,000 net profit, 40% ROI, break-even price 262500/122.5 PKR per maund (approximately PKR 2,142.86), break-even yield 25 maunds/acre, and PKR 37,500 budget surplus.

These are conditional arithmetic outputs based solely on supplied assumptions. They are not verified farm costs, prices, yield predictions, guarantees, probability estimates, suitability measures, or crop recommendations. No market defaults or live data source are included. Scenario and sensitivity behavior is documented in `docs/ECONOMIC_SCENARIOS.md`; application integration and multilingual UI are described in `docs/reports/M06_IMPLEMENTATION.md`. M07 remains outside this implementation.
