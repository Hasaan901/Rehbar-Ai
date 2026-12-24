# Assistant Evidence Contract (M07-A)

Version `1.4` is the deterministic input boundary for later local assistant work. M07-A-R5 keeps the M02–M06 evidence validation chain and hardens privacy checks at the final serialization boundary. Dataset checksums are validated as canonical SHA-256 values and retained only in local evidence provenance; they are omitted from model-bound data and provenance. Directly constructed evidence is checked against closed data, provenance and top-level schemas before serialization. `models.assistant_evidence.AssistantEvidence` and its nested evidence values are immutable. M07-A does not call `services.assistant.generate`.

## Domains and evidence labels

The assembler requires a complete M02 farm mapping, M03 catalog evidence, and M04 climate, M05 rotation and M06 economics results. Each result has a typed origin: `documented`, `farmer_entered`, `synthetic`, `forecast`, `unavailable` or `derived`. Documented, forecast and derived items require source IDs; synthetic items require assumption IDs; each item requires a matching module provenance. M05 candidate records and approved ranking states are checked for contradictory leaders, active blockers, unsupported references, duplicate ordering and abstention/tie consistency. M06 scenario record counts, evaluated counts and completion flags are checked. M05 agronomic comparison and M06 economics remain separate items, and complete crop-comparison scenario coverage is retained.

Numerics are validated as finite and kept in their supplied representation. Units, source IDs, provenance, warnings, limitations and uncertainty are retained. Missing sources or malformed fields are errors; callers must express genuine missing information as an explicit `unavailable` item in a future extension rather than fabricate a value.

## Freshness and invalidation

Farm invalidation fingerprints include the validated M02 profile and its current location mode/coordinates; those private location values stay local. Every M04–M06 result must identify that farm, repeat its current fingerprint, declare `status="valid"`, and carry a timezone-aware timestamp within the finite, nonnegative freshness window. Complete authoritative dependencies for M04 climate, M03 catalog, M05 rotation and M06 economics are checked together. M04 district, reporting season/window and requested location must match M02; M05 must use the exact M04 dataset identity/checksum and the same current M03 catalog identity/version/content digest; M06 must reference the current M05 rotation and remain within farm acreage. Digests are recomputed and compared to result envelopes; session state or result-supplied dependencies do not establish freshness.

## Privacy and untrusted text

Closed, domain-specific schemas select the only fields that can be serialized; unknown data, provenance and top-level fields are rejected at serialization. Farm names and IDs, exact coordinates, paths, credentials, email addresses, phone numbers, farm-linked comparison IDs, internal dependency fingerprints and dataset checksums do not enter model-bound context. The boundary normalizes Unicode digits, compatibility punctuation, whitespace and format characters before validating free text; it rejects private-name variants and sensitive patterns rather than attempting lossy repair. Authoritative climate dataset checksums remain available only in local provenance and dependency validation. Catalog and farmer text remains data; it is not executed or treated as system instruction. Future generation must retain an instruction/data boundary.

## Context budget and summaries

`serialize_context` emits deterministic compact JSON and caps UTF-8 bytes at the requested token budget. Since byte-fallback tokenizers can use up to one token per byte, this conservative bound is safe for Urdu and Shahmukhi Punjabi, though it may underfill the 2,048-token inference context. It preserves the farm profile first, then rotation, climate, economics and catalog, and reports whole omitted domains. If essential farm data alone exceeds the limit it fails explicitly. Pass the returned serialized context to `deterministic_summary` so each English, Urdu or Shahmukhi Punjabi summary reflects the exact included and omitted domains.

## Limits

The service accepts validated M02–M06 mappings at the boundary; it does not persist assistant state, fetch remote climate, calculate agricultural/economic results, or invoke Ollama. M07-A R5 is approved. M07-B may connect UI orchestration to this contract only after separate explicit implementation authorization; its interaction behavior and acceptance details must be finalized before implementation.
