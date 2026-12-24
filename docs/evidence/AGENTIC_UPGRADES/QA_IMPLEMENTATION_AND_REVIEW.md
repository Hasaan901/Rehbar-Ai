# Agentic Upgrades — Implementation & Independent QA Evidence Report

**Date:** 2026-12-23  
**Milestone:** Agentic Upgrades (Rehbar / Kisan AI)  
**Independent Reviewer Score:** **95/100**  
**Independent Reviewer Recommendation:** **APPROVE** (zero mandatory blockers)

---

## 1. Acceptance Criteria Matrix

| Requirement | Implementation Files | Verification | Status |
|---|---|---|---|
| **Voice-First AI Co-Pilot Home** (replaces 9-tab menu as default landing; 3 big buttons + EN/UR/PA Web Speech API) | [copilot_home.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/copilot_home.py), [copilot_orchestrator.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/copilot_orchestrator.py), [app.py](file:///Users/hasaanahmed/Desktop/lums-Hack/app.py) | `test_default_landing_is_voice_copilot_and_govt_portal_renders`, `test_copilot_utterance_parsing_and_orchestration`, `test_adversarial_utterance_parsing_ignores_non_area_numbers_and_html` | **PASS** |
| **9-Tab Menu Hidden Behind Toggle** (`Advanced / Officer Mode`) | [app.py](file:///Users/hasaanahmed/Desktop/lums-Hack/app.py), [auth_helpers.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/auth_helpers.py) | All legacy M01–M11 AppTest suites pass via `app_mode="advanced_tabs"`; true default verified as `farmer_voice` | **PASS** |
| **Input & Mandi Watchdog Agent** (auto-injected Govt/AMIS rates, overcharge/underpay alerts, green legume/diesel impact, human oversight gate) | [watchdog_agent.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/watchdog_agent.py) | `test_watchdog_flags_overcharge_and_underpay`, `test_watchdog_fair_rates_and_legume_bonus`, `test_watchdog_slight_dap_and_mandi_amber_alerts` | **PASS** |
| **Sharecropper (Batai 50/50) & Lease Protection Mode** + printable EN/UR/PA settlement sheet with SHA-256 stamp | [batai.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/batai.py), [extension_tables.py](file:///Users/hasaanahmed/Desktop/lums-Hack/storage/extension_tables.py) | `test_batai_50_50_split_and_html_sheet`, `test_lease_and_owner_settlement_math`, `test_tenure_storage_owner_isolated` | **PASS** |
| **Automated Outbound Flood & Heatwave Voice-Call Engine** (regional thresholds, simulated call + Press 1/2 human gate + CLI worker) | [alert_engine.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/alert_engine.py), [alert_worker.py](file:///Users/hasaanahmed/Desktop/lums-Hack/scripts/alert_worker.py) | `test_outbound_alert_regional_thresholds_and_human_gate`, dry-run worker exit `0` for `pk_punjab` & `ae_uae` | **PASS** |
| **Two-Way Privacy-Scrubbed Govt / Co-op Command Portal** (Farmer → Govt crisis tickets & opt-in demand; Govt → Farmer relief dispatch) | [govt_bridge.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/govt_bridge.py), [govt_portal.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/govt_portal.py) | `test_pii_scrubber_and_two_way_govt_bridge`, `test_adversarial_pii_scrubbing_formats` | **PASS** |
| **Config-Driven Pakistan ↔ UAE Regional Pack Switcher** (`PKR`/`maund`/`42°C` vs `AED`/`kg`/`48°C`) | [regions.yaml](file:///Users/hasaanahmed/Desktop/lums-Hack/data/regions.yaml), [regions.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/regions.py) | `test_regional_packs_load_pk_and_uae`, `test_unknown_region_falls_back_to_default` | **PASS** |

---

## 2. Independent Review Cycle Summary

### Round 1 — Score: **87/100 (REJECT)**
6 concrete defects identified and fixed:
1. **HIGH (Privacy):** Strengthened CNIC (dashed/spaced/dashless), phone (spaced/intl/parenthesized), and GPS (2+ decimal & labeled `lat`/`lon`) scrubbing regexes in `services/govt_bridge.py`.
2. **MEDIUM (Privacy):** Wired `strip_names=(current_user.display_name, current_user.username)` from `app.py` → `views/copilot_home.py` → `submit_crisis_ticket()`.
3. **MEDIUM (Correctness):** Required explicit area unit and disallowed negative signs in `_ACRE_RE`; stripped `<script>`/`<style>` blocks and HTML tags before intent matching in `services/copilot_orchestrator.py`.
4. **LOW (Scoping):** District-scoped incoming relief dispatches on the Farmer Home Screen.
5. **LOW (XSS Hardening):** Escaped `</` as `<\/` inside inline `<script>` JSON payloads in `views/copilot_home.py`.
6. **LOW (Consistency):** Added `DAP_SLIGHT_MARKUP` and `MANDI_SLIGHT_UNDERPAY` amber alerts with matching total accumulation in `services/watchdog_agent.py`.

### Round 2 (Re-Verification) — Score: **95/100 (APPROVE)**
All 6 fixes adversarially verified with **zero mandatory blockers**.

---

## 3. Test Execution Summary
- `compileall` (app, config, services, storage, views, `scripts/alert_worker.py`): **Exit 0**
- `scripts/alert_worker.py --dry-run` (`pk_punjab` 44.5°C & `ae_uae` 40 mm): **Exit 0**, thresholds verified
- `pytest -q tests/test_agentic_upgrades.py tests/test_m05_runtime_scope.py`: **16 passed** in 0.52s
- `pytest -q --ignore=tests/e2e` (full regression prior to Round 2 hardening): **676 passed, 4 pre-existing unrelated failures** unchanged (`test_assistant_context.py` x2, `test_climate_app.py` x2)

---

## 4. Residual Limitations (Non-Blocking)
- Regex utterance parser does not handle negation (e.g., `"سیلاب نہیں ہے، گندم 4 ایکڑ"`).
- Outbound voice-call worker uses simulated calls (no live Twilio/GSM integration).
- Govt/AMIS fertilizer and mandi rates use honest reference benchmarks (`official_reference_benchmark` / `indicative_pilot_benchmark`) when offline.
- 4 pre-existing unrelated failures in `tests/test_assistant_context.py` and `tests/test_climate_app.py` remain separate from this change set.
- `tests/e2e` was not re-run in this pass.
- Changes remain uncommitted in the working tree awaiting user authorization.
