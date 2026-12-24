# Kisan AI reproducibility workspace

This directory contains dataset manifests, structured descriptive outputs and lightweight experiment preparation utilities. It is not a recommendation engine and does not include completed research experiments.

## Verified inputs and source files

M04 retrieved public NASA POWER daily data for the three district reference points and one genuine Open-Meteo forecast. Dataset-specific request details, checksums, completeness, parameter units, time standard and geographic applicability are in `data/manifests/` and `data/climate/snapshots/`. The snapshots can be replayed offline without requesting the API again.

The user-named `DEVELOPMENT_PROMPT.md`, `EXPERIMENT_PROTOCOL.md`, `main.tex` and bibliography files were not found in the checked-out workspace before implementation. No claims are made about their content. The new `paper/main.tex` is an implementation-method draft and must be reconciled with the owner's canonical research documents before a paper submission.

## Structure

- `data/manifests/`: immutable provenance and checksums for genuine data.
- `experiments/configs/`: proposed deterministic experiment configuration; no experiment results are implied.
- `experiments/scripts/`: preparation and temporal leakage guard utilities.
- `experiments/results/`: intentionally empty until approved experiments run.
- `protocols/`: implementation data-handling protocol notes.
- `paper/main.tex`: methods draft limited to verified implementation facts.
- `evidence/M04/`: independent verification, genuine provider metadata and measured performance.

`services.climate_export.research_output` is the machine-readable interface for future experiments. It returns structured JSON-compatible values, not rendered UI text.

Synthetic missingness variants must be written under an experiment-specific output directory and retain the original dataset ID, seed, mask definition and transformation record. They must not replace or mutate a genuine dataset snapshot. Historical replay must select records by decision date before producing any statistic; future dates are rejected by the preparation helper.
