# BAT 405 — Final examination compliance review

Audit baseline: merged SQA/ETL commit `bc1bf36` (December 11, 2026). This audit distinguishes the historical Analytics Application implementation from the separately completed SQA project. Ratings are evidence assessments, not the professor's grades. Do not claim production readiness or full rubric compliance.

## Stage 3 — Data loading (10 criteria)

| # | Criterion | Assessment | Evidence / remaining boundary |
|---|---|---|---|
| 1 | Input, transformation run, batch and window | Partial | `docs/loading/README.md` pins the original S-01 batch and window. Expanded handovers contain run/batch IDs, source counts and hashes; reporting date range is not a full source extraction window. |
| 2 | Target system, purpose and schema | Verified | Local PostgreSQL `cignalcare_warehouse`; separate `warehouse` S-01 and `analytics` dimensional schemas. |
| 3 | Method, schedule and write strategy | Partial | Psycopg COPY to typed staging, full snapshot replacement; manually triggered Windows scheduled task passed. Airflow runtime and unattended midnight trigger not verified; professor acceptance of fallback pending. |
| 4 | Table types, purpose, keys and constraints | Verified | `pipeline/loading/analytics_schema.sql`, ERD and expanded load addendum below. |
| 5 | Load type, match keys and change handling | Verified for documented strategy | Full snapshot replacement, no SCD history; original S-01 insert-only, identical rerun skipped. Full refresh instead of incremental warehouse merge must be disclosed. |
| 6 | Load order and unmatched dimensions | Verified | Four dimensions before facts and daily summary; non-null unmatched foreign keys block the batch; nullable links where contract allows. |
| 7 | Preload checks | Partial | Local target, handover approval, hash/count/header, disk space and duplicate batch checks. Server capacity and current role permissions require operator check; typed staging/constraints are used. |
| 8 | Post-load checks and severity | Verified for demonstrated snapshots | Exact bidirectional typed-row equality, target keys/constraints and revenue reconciliation. All critical failures block publication; historical and synthetic receipts support results. |
| 9 | Load log fields and uses | Partial | Original S-01 detailed logs; expanded snapshot has batch-level attempt logs and table counts in audit, not complete per-table attempt logs or detailed error messages. |
| 10 | Transaction, rollback, idempotency, acceptance and mitigation | Partial | Original S-01 real rollback, expanded transaction design and verified rerun; dedicated mocked rollback and blocked invalid synthetic batch. No separately fault-injected expanded loader rollback. |

## Repository, issues, documentation, database, dashboard, roles and code (14 criteria)

| # | Criterion | Assessment | Evidence / remaining boundary |
|---|---|---|---|
| 1 | Clean repository and no raw data/credentials | Partial | `.gitignore` protects runtime and `.env`; pre-existing tracked transformed historical CSV requires authorization/privacy review. Do not republish it outside authorized channels. |
| 2 | README setup and load instructions | Verified | Root README and stage documentation. |
| 3 | Meaningful commit history | Verified | Existing stage commits, merged PRs #41–43, and SQA checkpoints. |
| 4 | Issues with clear acceptance criteria | Partial | Existing closed Lab 3/4 issues; final Stage 3/dashboard follow-up issues must be created with actual acceptance criteria. |
| 5 | Issues linked to implementation, completed issues closed | Partial | Link actual prior PRs and new final-audit changes; do not backdate issues or close unfinished work. |
| 6 | Issue-to-code traceability | Partial | Existing stage documentation; follow-up issue templates provide paths and evidence. Actual issue links and closure still required. |
| 7 | Readable code / no hardcoded credentials | Partial | Source review and environment configuration; no comprehensive secret scan or lint audit performed. |
| 8 | Markdown documentation matches code | Verified for historical scope | Stage specifications and this expanded-loading addendum; outstanding limitations explicitly retained. |
| 9 | ERD and keys/relationships | Verified | `assets/warehouse-erd.png`, SQL schema. |
| 10 | Presentation and database consistency | Pending | Rehearsal and live assessment deliberately deferred. |
| 11 | Usable business dashboard | Data generation verified; visual review pending | Actual committed warehouse counts, revenue and ticket reconciliation passed. Browser filtering and usability still require operator review. |
| 12 | Assigned roles and actual contributions | Partial | Existing ETL issues and SQA lead-confirmed attribution; individual contribution links must reflect real work. |
| 13 | Validation, loading, rollback, rerun logic | Verified within tested scope | Historical load/rerun and S-01 rollback, synthetic success/rejection and 76 local regression tests. Expanded loader fault injection is not established. |
| 14 | End-to-end data flow and reconciliation | Verified within demonstrated scope | Historical 478-source-row coverage and 15-row synthetic integration with verified output. Fresh Supabase execution and unattended scheduling remain unverified. |

## Expanded warehouse loading addendum

Input: approved `state/analytics_handover/<run>/handover.json` with seven hashed transformed CSV files; batch ID and transformation run ID are recorded. The actual historical run lineage is in `docs/final-compliance-audit.md`. The S-01 input window is in `docs/loading/README.md`. The expanded snapshot does not record an independent all-table extraction-window field; reporting-date ranges must not be confused with source windows.

Target: `cignalcare_warehouse.analytics`, PostgreSQL. `pipeline/loading/load_snapshot.py` loads only approved transformed outputs. It verifies target identity, exact columns, SHA-256, count, row width, available local log disk space and prior snapshot identity. It COPYs typed temporary tables, locks the current snapshot table, replaces the seven-table snapshot in dependency order and performs bidirectional `EXCEPT ALL` comparison before atomic commit of rows, audit and current pointer. Identical approved reruns are skipped after reconciliation. A conflicting previous run is rejected. No extraction/transformation occurs in the loader.

| Table | Type and purpose | Key / relationships |
|---|---|---|
| dim_date | Date dimension | date_key PK; full_date unique and required |
| dim_subscriber | Subscriber dimension | subscriber_key PK; source_user_id unique and required |
| dim_plan | Plan dimension | plan_key PK; source_plan_id unique; nonnegative plan amount |
| dim_issue | Issue dimension | issue_key PK; normalized_issue_key unique |
| fact_transaction_activity | Transaction/request facts | source_type + source_record_id PK; required date FK; nullable subscriber and plan FKs; nonnegative amount |
| fact_support_activity | Support event facts | source_type + source_record_id PK; required date and issue FKs; nullable subscriber FK |
| daily_analytics_summary | Derived daily summary | summary_date PK; required measures; optional top issue/location |
| snapshot_audit | Control / audit | run_id PK; batch ID, handover digest, loaded timestamp, table counts |
| current_snapshot | Control / current pointer | singleton PK with true-only check; run_id FK to snapshot_audit |

See `pipeline/loading/analytics_schema.sql` for all physical fields, NOT NULL checks and types. Match keys are the primary keys above; the full approved snapshot replaces current rows instead of merging per-key changes. Late changes/deletions require a new complete approved snapshot; no SCD history. Original S-01 warehouse remains separate and is not refreshed by this loader. Unmatched non-null parent references fail upstream or at target constraints; null is retained only when allowed. Critical checks: target identity, approval, artifact integrity, schema, counts, constraints and typed row equality. Server capacity and permission uncertainty require operator review. Batch attempt metadata: run/batch/transformation IDs, counts, status, timestamps, version, digest and exception type/code on failure. Table counts are in snapshot audit, not separate per-table attempts. Duration is derived from timestamps. Failed snapshot publication rolls back, and the operator investigates before retry. Existing logs and rejected artifacts are retained locally according to documented policy. No automatic notification, backup or retention service is claimed.

## SQA boundary

19 mandatory cases, 22 dedicated tests and 76 full local regression tests passed. Synthetic success and expected failure demonstrations verified; CI passed on merged `main`: https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48712346298. The three dedicated unit suites are separate from supplemental historical tests. Author names were recorded by project-lead attestation; independent individual commit evidence remains separate. No SQA test changes are needed for this audit.

## Local dashboard verification

The read-only dashboard generator successfully reconciled the current committed snapshot with its audit counts, completed transaction facts and ticket facts. Generated aggregate data and the receipt are retained under ignored `state/final_dashboard/`; no historical data or credentials are added to Git. Browser visual review remains pending.
