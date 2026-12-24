# R4 Finding Reproduction Before R5 Corrections

Against the R4 source state (`2cdaf8bbc1766f02c22ffdc9fd0ecd7d936cbda8`), two direct-construction probes were executed before production changes.

1. **R4-B01 confirmed:** a climate `EvidenceItem` with `data.dataset_checksum = {"private_path": "/Users/example/secret.txt"}` serialized that nested value into model context. The checksum privacy exception skipped its descendants.
2. **R4-B02 confirmed:** direct evidence serialization retained unknown data and provenance fields, and a subclass overriding `AssistantEvidence.to_dict()` added an unknown top-level field that also appeared in the context.

The two reproducer assertions passed against R4, confirming the leaks. `reproduction_before_fix.log` records the command result (`2 passed`). The final R5 regression tests invert those assertions and require `EvidenceError`.
