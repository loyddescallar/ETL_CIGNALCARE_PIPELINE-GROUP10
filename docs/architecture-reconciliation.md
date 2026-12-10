# Architecture Reconciliation

## Original Lab 2 design and implemented local demonstration

| Component | Original proposal | Implemented / demonstrated |
|---|---|---|
| Source | Supabase PostgreSQL, eight tables | Same scope; validated historical local extraction |
| Orchestration | Apache Airflow, daily midnight | DAGs retained; Windows Task Scheduler local historical execution verified |
| Transformation | SQL | Python mapping and validation, existing S-01, SQL daily aggregation |
| Target | PostgreSQL analytics schema | Dedicated local PostgreSQL `analytics` schema, seven data tables and two control tables; original `warehouse` unchanged |
| Load strategy | Daily incremental processing | Full approved snapshot refresh for dimensional analytics; S-01 insert-only preserved |
| Keys | Surrogate dimension/fact IDs | Source-based dimension keys, namespaced issue keys and composite fact keys |
| Reports | Transaction and support analytics | Historical daily summary and reconciliation verified |

## Execution and scope

    python -m pipeline.run_windows_batch --mode historical

The historical task verifies approved local extraction files, transforms and approves a dimensional snapshot, loads it transactionally, and verifies analytics. It does not query Supabase. The existing S-01 runner and queue are retained for their original scope. Do not run competing warehouse writers concurrently.

Airflow is unverified on this machine. Fresh read-only extraction is guarded and not scheduled; the original production daily design is not claimed as deployed. The new controlled incremental module is separate from the full-refresh analytics snapshot path. The team should obtain professor acceptance of these implementation differences before presenting them as approved design changes.

See [final verification](final-compliance-audit.md), [analytics snapshot](analytics-snapshot.md), [controlled extraction](extraction/controlled-extraction.md), [Windows scheduling](windows-scheduling.md), and [Airflow design](airflow-orchestration.md).
