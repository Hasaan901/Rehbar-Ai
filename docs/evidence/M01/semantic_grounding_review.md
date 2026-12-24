# M01 Model Output Grounding Review

The benchmark has two preserved execution artifacts: `model_benchmark_prior_run.json` (warm-model run, retained from the earlier M01 evidence) and `model_benchmark.json` (R1 run where Ollama confirmed the model was not resident before the first request). Both use the synthetic values rainfall **412 mm**, irrigation **3 events**, and yield scenario **5.2 tonnes per hectare**.

| Response | Numeric strings | Correct meaning and units | Unsupported numerical claims | Language coherence |
|---|---|---|---|---|
| Prior first English | 412, 3, 5.2 present | Rainfall 412 mm, irrigation 3 events, yield 5.2 tonnes/ha all correct | None observed | Coherent English |
| Prior warm English | 412, 3, 5.2 present | Each value remains attached to the correct metric; units preserved | None observed | Coherent English |
| Prior Urdu | 412, 3, 5.2 present | Not reliable: labels are malformed; yield unit/meaning is not preserved | No extra numeric value observed | Incoherent Urdu |
| R1 first English (model cold start) | 412, 3, 5.2 present | Rainfall 412 mm, irrigation 3 events, yield 5.2 tonnes/ha all correct | None observed | Coherent English |
| R1 warm English | 412, 3, 5.2 present | Each value remains attached to its metric with the supplied units | None observed | Coherent English |
| R1 Urdu | 412, 3, 5.2 present | Not reliable: terms for rainfall/irrigation are unclear and the yield unit is rendered incorrectly | No extra numeric value observed | Incoherent Urdu |

**Conclusion:** digit-string preservation is not semantic grounding. The two English outputs in each run correctly explain the supplied values and did not add other numeric claims. The Urdu outputs fail semantic and fluency review despite containing all three digit strings. Do not rely on this model sample for Urdu agricultural explanations. This is a small synthetic check, not a guarantee about future responses.
