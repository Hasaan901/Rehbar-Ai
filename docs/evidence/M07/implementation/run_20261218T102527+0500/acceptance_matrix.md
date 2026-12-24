# M07-A-R4 Acceptance Matrix

Status: implementation evidence only; independent review pending. No approval is claimed.

Final suite totals: complete repository suite **423 passed, 0 failed**; focused M07 evidence suite **82 passed, 0 failed**.

| Acceptance item | Correction / verification | Result |
|---|---|---|
| Controlled, fail-closed model projection | Retained closed per-domain field schemas; digest-shaped M03 catalog metadata is used for local dependency binding then omitted from model data; unknown fields remain excluded. | PASS |
| Fourteen confirmed privacy defects | Regression probes cover Unicode coordinate digits/separators; fullwidth, tabbed and dash-separated credentials; ASCII, fullwidth-at and obfuscated email; plain, punctuated and localized-digit phone; double-space, hyphenated and zero-width private names; and a 64-character digest embedded in permitted text. | PASS — all 14 blocked |
| Privacy normalization and structured evidence guard | NFKC normalization, Unicode digit mapping, format/control-character handling, punctuation normalization and whole-projection checks run before context serialization. | PASS |
| Internal identifiers and fingerprints stay local | Farm/dependency fingerprints and M05 private comparison identifiers are not in `AssistantEvidence.to_dict`; hash-like untrusted text is rejected; dataset checksums remain source provenance. | PASS |
| Multilingual behavior retained | Existing English, Urdu and Shahmukhi Punjabi summaries and M03 multilingual fields remain covered by the focused and complete regression suites. | PASS |
| M02–M06 and prior regression behavior | Producer-backed evidence tests and the complete repository test suite, including Chromium M02 lifecycle regression. | PASS |
| Bounded context and evidence reporting | Existing context budget, omission, warnings/provenance/limitations and deterministic summary tests remain in the complete suite. | PASS |
| Independent review follow-up probes | Added rejection for letter-spaced credential labels (`a p i key`) and numeric-equivalent coordinate strings (extra trailing zeros and scientific notation). | PASS |
| Internal ID leakage through permitted text/direct contracts | Current M04–M06 internal IDs/fingerprints are checked against projected text; serializer rejects private field names even for directly constructed contracts. | PASS |
| No model generation / no downstream milestone | The existing no-generation test passed; no Ollama/Qwen integration or M07-B implementation was added. | PASS |
| Local evidence, no ZIP | Run logs, this matrix, implementation report and Git metadata are retained under `docs/evidence/M07/` and `docs/reports/`. | PASS |

## Confirmed R3 privacy defects

| Defect | Probe | Result |
|---|---|---|
| Arabic-Indic coordinate digits and Arabic decimal/comma separators | `٣١٫٤٠٠٠، ٧٣٫١٠٠٠` | Rejected |
| Fullwidth credential separator | `api_key：sekrit` | Rejected |
| Tab inside credential key | `api\tkey = sekrit` | Rejected |
| Unicode dash in token phrase | `access token – sekrit` | Rejected |
| ASCII email address | `farmer@example.org` | Rejected |
| Fullwidth at-sign email | `farmer＠example.org` | Rejected |
| Obfuscated email | `farmer [at] example [dot] org` | Rejected |
| Plain phone number | `+92 300 1234567` | Rejected |
| Parenthesized/punctuated phone | `(0092) 300-123-4567` | Rejected |
| Arabic-Indic phone digits | `+۹۲ ۳۰۰ ۱۲۳۴۵۶۷` | Rejected |
| Repeated whitespace in private farm name | `Ayesha  Khan` | Rejected |
| Punctuation in private farm name | `Ayesha-Khan` | Rejected |
| Zero-width character in private farm name | `Ayesha​Khan` | Rejected |
| SHA-256-like dependency fingerprint in permitted text | 64 hexadecimal characters | Rejected |
| Reviewer-found letter-spaced credential key | `a p i key = abc123` | Rejected after follow-up correction |
| Coordinate precision expansion | `31.400000` for private `31.4` | Rejected after follow-up correction |
| Coordinate scientific notation | `3.14e1` for private `31.4` | Rejected after follow-up correction |

## Residual limitations

The privacy guard is fail-closed for the allowlisted structured projection and the covered Unicode and sensitive-pattern representations. It cannot prove absence of arbitrary steganographic or novel encodings in free text. Benign text that resembles a coordinate pair, credential, email, phone, path, private name or digest can be rejected. Independent review should add attacks against these boundaries; no automated result constitutes approval.
