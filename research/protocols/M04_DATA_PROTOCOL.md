# M04 data preparation protocol

- Genuine NASA POWER and Open-Meteo source payloads remain separately identified from derived normalized records.
- Input snapshots are immutable by workflow; hashes are checked before analysis.
- Missing observations remain null. Synthetic degradation is a separate experiment output with deterministic seed.
- Seasonal Rabi and Kharif reporting windows are marked as prototype assumptions.
- Historical replay must filter to dates on or before the simulated decision date before aggregation.
- No crop-ranking outcomes, model performance, or scientific validation results are generated in M04.
