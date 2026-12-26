# NEXUS Automated Testing & Acceptance Report

- **Generated At (UTC):** 2026-12-26T04:20:05.297837+00:00
- **Total Tests:** 25 | **Passed:** 25 | **Failed:** 0 | **Errors:** 0
- **Pass Rate:** 100.0%

## Test Results

| # | Suite | Test Name | Status | Duration (s) | Details |
|---|---|---|---|---|---|
| 1 | `tests.test_acceptance` | `test_01_idempotent_batch_replay_no_duplicates` | **PASS** | 4.112 | Passed all assertions. |
| 2 | `tests.test_acceptance` | `test_02_partial_load_safe_staging_recovery` | **PASS** | 4.14 | Passed all assertions. |
| 3 | `tests.test_acceptance` | `test_03_schema_drift_detected` | **PASS** | 0.013 | Passed all assertions. |
| 4 | `tests.test_acceptance` | `test_04_payment_reconciliation_exact_variance` | **PASS** | 3.692 | Passed all assertions. |
| 5 | `tests.test_acceptance` | `test_05_late_arriving_data_watermark_and_backfill` | **PASS** | 3.859 | Passed all assertions. |
| 6 | `tests.test_acceptance` | `test_06_two_approved_recovery_simulations_before_after` | **PASS** | 4.264 | Passed all assertions. |
| 7 | `tests.test_acceptance` | `test_07_ai_disabled_deterministic_pipeline_continues` | **PASS** | 3.989 | Passed all assertions. |
| 8 | `tests.test_acceptance` | `test_08_unapproved_or_rejected_action_cannot_execute` | **PASS** | 3.588 | Passed all assertions. |
| 9 | `tests.test_ai_fallback` | `test_response_validator_accepts_valid_contract` | **PASS** | 0.002 | Passed all assertions. |
| 10 | `tests.test_ai_fallback` | `test_response_validator_rejects_malformed_json` | **PASS** | 0.0 | Passed all assertions. |
| 11 | `tests.test_ai_fallback` | `test_response_validator_blocks_destructive_sql` | **PASS** | 0.001 | Passed all assertions. |
| 12 | `tests.test_ai_fallback` | `test_insufficient_evidence_returns_needs_investigation` | **PASS** | 0.0 | Passed all assertions. |
| 13 | `tests.test_ai_fallback` | `test_diagnosis_api_works_in_fallback_mode` | **PASS** | 3.756 | Passed all assertions. |
| 14 | `tests.test_approval` | `test_protected_endpoint_requires_jwt` | **PASS** | 3.598 | Passed all assertions. |
| 15 | `tests.test_approval` | `test_unapproved_recovery_is_blocked` | **PASS** | 3.787 | Passed all assertions. |
| 16 | `tests.test_approval` | `test_rejected_action_cannot_execute_and_is_audited` | **PASS** | 3.856 | Passed all assertions. |
| 17 | `tests.test_incidents` | `test_all_six_incidents_detected` | **PASS** | 4.305 | Passed all assertions. |
| 18 | `tests.test_incidents` | `test_priority_scoring_formula_normalized` | **PASS** | 0.0 | Passed all assertions. |
| 19 | `tests.test_incidents` | `test_incidents_api_returns_ranked_list_with_evidence` | **PASS** | 4.357 | Passed all assertions. |
| 20 | `tests.test_ingestion` | `test_supported_csv_loads_and_preserves_raw` | **PASS** | 0.006 | Passed all assertions. |
| 21 | `tests.test_ingestion` | `test_invalid_file_extension_rejected` | **PASS** | 0.003 | Passed all assertions. |
| 22 | `tests.test_ingestion` | `test_json_ingestion_supported` | **PASS** | 4.33 | Passed all assertions. |
| 23 | `tests.test_ingestion` | `test_schema_drift_detects_all_four_drift_types` | **PASS** | 0.012 | Passed all assertions. |
| 24 | `tests.test_reconciliation` | `test_payment_reconciliation_exact_counts_and_variance` | **PASS** | 3.906 | Passed all assertions. |
| 25 | `tests.test_recovery` | `test_quarantine_and_deduplicate_simulations_with_scorecard` | **PASS** | 4.137 | Passed all assertions. |
