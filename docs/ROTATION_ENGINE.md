# M05 Crop Rotation Engine

The Crop Rotation page reads the validated active farm through `get_active_farm_context()` and creates an immutable input snapshot. It keeps the previous crop and the farmer's intended next crop as separate fields. Candidate IDs come from the approved M03 knowledge catalog: wheat, chickpea and mustard for the Rabi MVP scope; rice, maize and mung bean for Kharif. Scope membership describes the application boundary only.

Evidence-first mode is the default. The source catalog is descriptive and does not authorize numerical suitability factors. The engine therefore shows documented crop facts, transitions, source references and matching offline climate exposure while abstaining from a numerical ranking.

An explicit hypothetical mode allows visible, editable preference values for arithmetic demonstration. It requires acknowledgement and records scenario identity, assumption IDs, provenance, rationale and limitations. Synthetic assumptions do not come from catalog facts or climate records. An index is calculated only over the same common factor set for each candidate; the original weights are not candidate-normalized. At least 60% original weight coverage and the configured climate and water factors are required. Profitability is unavailable in M05.

Historical climate is read offline from the matching custom-coordinate cache or a checksum-verified district snapshot. A custom farm without a matching cache has no historical context; a district reference can be selected separately and is labeled as a location substitution. Historical reports are descriptive and never become crop scores.

Results carry a deterministic input fingerprint, structured abstention and warning codes, coverage buckets, source and assumption references, and explicit limitations. The privacy-reduced export removes farm name, profile ID and farm coordinates.

Run the full M05 verification with `.venv/bin/python scripts/run_review.py --module M05`. The implementation does not call an LLM or weather provider during comparisons.

## M05-R1 corrective contract

- Historical ranking eligibility requires at least 90% jointly valid daily observations across all required variables and at least 10 complete reporting periods by default. These are engineering guards, not agronomic thresholds. The reporting season and location must match. Custom-location data must carry matching requested coordinates; a district reference for a custom farm requires explicit substitution. Provider grid coordinates are not exact field measurements.
- The canonical dependency fingerprint includes farm inputs and identity, intended crop, analysis mode, historical dataset identity/checksum and reporting context, catalog/source registry, scenario assumptions and acknowledgement, policy and engine version. Language is presentation-only. A changed dependency invalidates the previous result and requires explicit comparison again.
- `highest_index_candidate` identifies the numerical maximum where computed; `scenario_leader` is not an accepted leader for a sensitive, tied, near-tied, blocked or stale result. The default near-tie margin is five index points. Sensitivity is a limited one-factor-at-a-time check, not statistical confidence.
- Strict input validation rejects malformed policy/assumption records, duplicate assignments, nonfinite or out-of-range scores, conflicting policy representations and zero-denominator comparisons.
- Candidate-specific documented facts and next actions are available without ranking. Important decision labels are deterministic in English, Urdu and Shahmukhi Punjabi; some original source details remain labeled in English. Native-speaker validation is outstanding.
- The reduced export uses explicit nested field selection and excludes direct identity, coordinates and arbitrary private free text. It is not anonymous; use synthetic profiles for public research.

The M05-R1 review requires 65 criteria and 15 genuine browser screenshots; successful backend execution does not constitute independent approval.

## M05-R2 validation and public export boundary

Climate contexts must match the approved descriptive reporting-window catalog in
season ID, start/end month and day, and cross-year flag, including exact value
types. A SHA-256 identifier must contain exactly 64 hexadecimal characters;
format validation alone is not cryptographic authentication of arbitrary input.
The engine and service use the same eligibility validator. Engine version 1.0.1
invalidates older dependency fingerprints. The unused legacy `public_result`
helper is removed; use `services.rotation_service.export_rotation_result` for
privacy-reduced sharing. The reduced output is not anonymous. No reporting
window, historical snapshot, factor weight or agricultural fact is changed.
The four R2 regression tests are required in the final acceptance evidence.
Final automated verification and independent approval remain pending.
