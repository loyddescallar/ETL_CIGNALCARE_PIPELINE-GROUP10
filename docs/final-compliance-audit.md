# Final ETL Compliance Audit

## Verified scope

As of December 10, 2026, the local historical demonstration represents all eight source tables (478 records) in seven analytics tables. The original S-01 warehouse (138 records) is retained. This audit supersedes the earlier S-01-only checkpoint; the earlier evidence remains in Git history and the stage-specific documentation.

## Lab 3 and Lab 4

- The historical source baseline and local artifact validation cover all eight tables. Counts, columns, keys, hashes and subscriber/plan relationships were checked. The controlled extractor uses read-only repeatable-read and advances its checkpoint only after a complete validated batch; this new path has offline tests, not a fresh Supabase execution.
- Transformation consumes approved extraction artifacts, applies S-01 receiver model standardization and dimensional mapping, checks relationships and prepares daily aggregates before loading. The expanded handover contains table counts and hashes. Historical records were not re-extracted during loading.
- Source records are not silently discarded. Invalid critical inputs block the batch. Original S-01 acceptance and quarantine rules remain documented. The expanded snapshot stops on a critical validation error.

## Lab 5 traceability

| Section | Implementation / evidence | Boundary |
|---|---|---|
| 1. Input and target | Approved handover; local PostgreSQL analytics schema; midnight historical schedule | Fresh operational daily extraction not verified |
| 2. Table and column specification | Seven analytics tables and two control tables; SQL schema, keys, FK constraints and indexes | Target differs in key design from initial proposal; see architecture reconciliation |
| 3. Load strategy | Transactional full snapshot refresh, dimensions before facts, idempotent same-run rerun; existing S-01 insert-only retained | Not an incremental dimensional merge; no SCD history |
| 4. Pre-load validation | Local target guard, approved status, hash, count, header, staging and capacity checks | Recurring server capacity is manual; expanded loader checks column order and relies on typed staging and constraints |
| 5. Post-load reconciliation | Exact typed-row comparison, source coverage, FK constraints, monetary and summary reconciliation | Historical dataset verified; fresh source not verified |
| 6. Metadata and logs | Batch/run IDs, hashes, counts, status, timestamps, version, audit and receipt | Duration derivable from timestamps; expanded snapshot uses batch-level logs rather than separate per-table attempt logs |
| 7. Retention and access | Documented 12-month local retention and restricted authorized access; backup guidance | Operational policy, not an automated retention/backup service |
| 8. Acceptance and rollback | Failed validation blocks publication; transaction rollback; duplicate rerun verified; stage failure blocking tested | Actual rollback fault test previously performed on S-01; expanded snapshot rollback is designed, not separately fault-injected. Notification and retry manual |
| 9. Problems and mitigation | Stage-specific documentation, WSL fallback, lock recovery, reconciliation and retry procedures | Scheduler substitution requires academic acceptance |

## Actual local execution evidence

| Analytics table | Historical records |
|---|---:|
| `dim_date` | 52 |
| `dim_subscriber` | 107 |
| `dim_plan` | 8 |
| `dim_issue` | 16 |
| `fact_transaction_activity` | 168 |
| `fact_support_activity` | 195 |
| `daily_analytics_summary` | 52 |

- 478 source rows represented in base dimensions and facts; dates, issues and daily summaries are derived.
- S-01 original warehouse count: 138; unchanged by analytics integration.
- PostgreSQL snapshot load and same-handover rerun: SUCCESS then SKIPPED_ALREADY_LOADED.
- Exact financial and daily summary reconciliation: PASS. Revenue counts completed prepaid transactions only, not duplicated linked load requests.
- Final local regression: 64/64 PASS, no skips or failures. Earlier clean checkout: 50 passed, 2 historical tests skipped at the 52-test checkpoint; expanded clean checkout not independently repeated.
- Windows Task Scheduler task: CignalCare-ETL-Daily-Demo; daily 12:00 AM local time, interactive user, no overlapping task instances.
- Manually triggered scheduled task on December 10, 2026 at 9:38 PM local time: exit code 0 (operator terminal evidence).
- Receipt `WIN-ETL-044a7f4b8bf74d27a7c2dbeabb413ab8`: SUCCESS, four stages PASS, 3.115 seconds.
- Scheduled transformation lineage: `AN-TRN-6c1c1c2ca4624df5a395c0a6d568ae31`.
- Local evidence: `state/analytics_snapshot_verification.json`, `state/windows_scheduled/`, `state/final_verification/regression.log`. These are intentionally excluded from public Git commits.

## Remaining limitations and approvals

The historical demonstration passed; it does not establish unattended daily production extraction or a natural midnight trigger execution. Airflow DAG definitions are retained but not executed because the local WSL runtime could not initialize. The Windows scheduler alternative and full-refresh strategy should be disclosed to the professor for acceptance against Lab 2. The local scheduled task requires the account to be logged in. The live-read option is not activated. Controlled incremental database execution, late/backdated change handling and deletion reconciliation remain unverified. Historical data includes demonstration records; analytics are not proof of current business performance. Existing tracked historical CSV data requires an authorization/privacy review before public distribution; no new raw source data is staged. This is Analytics Application evidence, not certification of the separate SQA assignment.
