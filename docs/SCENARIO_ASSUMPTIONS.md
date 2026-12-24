# M05 Synthetic Scenario Assumptions

`data/scenarios/rotation_demo.json` contains 24 example preference values: four factors for each of the six supported crop IDs. The file is disabled by default. The interface only uses values for candidates in the farm's seasonal MVP scope.

These values are synthetic and illustrate the arithmetic interface. They are not measurements, sourced crop performance, a Punjab suitability model, or planting advice. Users can toggle each factor and edit values from 0 to 100. Every used value carries its assumption ID, scenario version, individual provenance, rationale and limitations into the structured result.

Climate and water are required scenario factors; all compared crops must have values for the same factor set. Original factor weights total 100 points. Coverage is reported separately, with a 60% minimum; profitability's 15% weight is unavailable in M05. No candidate-specific normalization or probability is produced. One-factor-at-a-time ±10-point perturbations indicate sensitivity only; they do not quantify exhaustive uncertainty.

Do not use these demonstration values as crop suitability evidence or an agricultural recommendation.

## M05-R1 provenance correction

Unchanged demonstration values retain `synthetic_demo`; individually edited values become `user_supplied`. Returning to the original configured value restores its original provenance. A configured policy assumption retains `explicitly_configured_policy` unless edited. Other rows are unaffected. Mixed hypothetical provenance categories share the same scale and common denominator; they remain hypothetical, never sourced agricultural computation. Provenance changes are reflected in the dependency fingerprint, structured result and privacy-reduced export.
