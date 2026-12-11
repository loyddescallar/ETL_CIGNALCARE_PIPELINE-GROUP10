<p align="center">
  <img src="assets/cignal-logo.png" alt="Cignal" width="210" />
  &nbsp;&nbsp;
  <img src="assets/descallar-satellite-services-logo.png" alt="Descallar Satellite Services" width="150" />
</p>

<h1 align="center">CignalCare+ ETL Pipeline</h1>
<p align="center"><strong>Daily Support and Transaction Analytics Batch Pipeline</strong><br>Descallar Satellite Services • Analytics Application • Group 10</p>
<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white">
  <img alt="Supabase" src="https://img.shields.io/badge/Supabase-3FCF8E?logo=supabase&logoColor=white">
  <img alt="Batch Processing" src="https://img.shields.io/badge/Processing-Batch-475569">
  <img alt="Verified tests" src="https://img.shields.io/badge/Verified%20local%20tests-64%2F64-success">
</p>

---

## Project Overview

CignalCare+ is a Subscriber Support, Transaction, and Records Management System for Descallar Satellite Services. This ETL project converts selected operational PostgreSQL records into a separate analytics-ready warehouse for transaction monitoring, subscriber support analysis and daily management reporting.

The pipeline validates extraction artifacts, transforms and standardizes data, loads approved outputs into PostgreSQL, and reconciles analytical results. The verified academic demonstration uses an authorized historical dataset; it does not modify the operational database.

| Verified source records | Source tables | Analytical tables | Local regression tests |
| :---: | :---: | :---: | :---: |
| **478** | **8** | **7** | **64/64 passed** |

## Group 10 — Analytics Application

Project: **CignalCare+ Daily Support and Transaction Analytics Batch Pipeline**. The group maintains its extraction, transformation, loading, orchestration, testing and technical documentation in this repository. Individual role assignments are maintained separately in the group's project records.

## End-to-End Architecture and Data Lineage

![ETL architecture diagram](assets/etl-architecture.png)

<details>
<summary>Editable Mermaid architecture</summary>

```mermaid
flowchart TD
    S[Supabase PostgreSQL] -. Guarded live path, unverified .-> X[Stage 1: Extract or validate]
    H[Approved historical artifacts] --> X
    W[Windows Task Scheduler: historical demo] --> X
    O[Airflow DAG: runtime unverified] -. Alternative .-> X
    X --> T[Stage 2: Transform and validate]
    T --> G{Approved handover?}
    G -->|No| F[Hold and investigate]
    G -->|Yes| L[Stage 3: Atomic local PostgreSQL load]
    L --> V[Stage 4: Verify analytics]
    V --> D[Daily management reporting]
```

</details>

| Stage | Implementation | Responsibility |
|---|---|---|
| Extraction | `pipeline/extraction/controlled_extraction.py` | Read-only snapshot, source count and CSV reconciliation, keys, batch-level checkpoint |
| Transformation | `pipeline/transformation/transform_snapshot.py` | Approved inputs, S-01 receiver model standardization, dimensional mapping, exact monetary handling and SQL aggregation |
| Loading | `pipeline/loading/load_snapshot.py` | Approved handover, hashes and counts, typed staging, atomic full snapshot refresh and post-load reconciliation |
| Analytics | `analytics.daily_analytics_summary` | Daily transaction and support summaries derived during transformation and verified after loading |
| Orchestration | `pipeline/run_windows_batch.py` | Sequential stage execution, failure blocking and execution receipts |
| Airflow | `orchestration/dags/cignalcare_etl.py` | Original orchestration design; DAG definitions retained, runtime unverified |

The legacy S-01 insert-only loader and its separate `warehouse` schema remain available. The expanded dimensional pipeline uses the `analytics` schema in the dedicated local PostgreSQL database.

## Source Data — Verified Historical Baseline

| Source table (`public`) | Records | Analytical use |
|---|---:|---|
| `users` | 107 | Subscriber dimension |
| `prepaid_plans` | 8 | Plan dimension |
| `prepaid_transactions` | 110 | Transaction activity and completed transaction amounts |
| `load_requests` | 58 | Request, payment and fulfillment activity |
| `tickets` | 37 | Ticket volume and resolution status |
| `technician_requests` | 19 | Technician-request activity |
| `troubleshoot_outcomes` | 138 | Self-service outcomes and receiver model standardization |
| `support_incidents` | 1 | Incident activity |
| **Total** | **478** | |

## Database Design (ERD)

The PostgreSQL database `cignalcare_warehouse` contains a dimensional `analytics` schema. The following diagram shows selected implemented keys and relationships; the [SQL schema](pipeline/loading/analytics_schema.sql) is the authoritative full column and constraint specification.

![Warehouse entity relationship diagram](assets/warehouse-erd.png)

<details>
<summary>Editable Mermaid ERD</summary>

```mermaid
erDiagram
    dim_date ||--o{ fact_transaction_activity : date_key
    dim_date ||--o{ fact_support_activity : date_key
    dim_subscriber o|--o{ fact_transaction_activity : subscriber_key
    dim_subscriber o|--o{ fact_support_activity : subscriber_key
    dim_plan o|--o{ fact_transaction_activity : plan_key
    dim_issue ||--o{ fact_support_activity : issue_key
    snapshot_audit ||--o| current_snapshot : run_id

    dim_date {
        integer date_key PK
        date full_date UK
    }
    dim_subscriber {
        integer subscriber_key PK
        integer source_user_id UK
        text location
        text account_status
    }
    dim_plan {
        integer plan_key PK
        integer source_plan_id UK
        text plan_code
        numeric plan_amount
    }
    dim_issue {
        text issue_key PK
        text normalized_issue_key UK
        text issue_label
        text issue_category
    }
    fact_transaction_activity {
        text source_type PK
        integer source_record_id PK
        integer date_key FK
        integer subscriber_key FK
        integer plan_key FK
        numeric amount
        boolean is_completed
    }
    fact_support_activity {
        text source_type PK
        text source_record_id PK
        integer date_key FK
        integer subscriber_key FK
        text issue_key FK
        text activity_status
        boolean is_resolved
        text canonical_model_id
    }
    daily_analytics_summary {
        date summary_date PK
        integer total_transactions
        numeric total_transaction_amount
        integer total_load_requests
        integer total_tickets
        integer troubleshooting_sessions
    }
    snapshot_audit {
        text run_id PK
        text batch_id
        text handover_sha256
        jsonb counts
    }
    current_snapshot {
        boolean singleton PK
        text run_id FK
    }
```

</details>

`daily_analytics_summary` is derived from the activity facts, rather than connected to them by a declared foreign key. The audit and current-snapshot tables are operational control tables, not additional analytical tables.

### Verified Warehouse Counts

![Actual warehouse record counts](assets/verified-warehouse-counts.png)

| Table | Type | Records |
|---|---|---:|
| `dim_date` | Dimension | 52 |
| `dim_subscriber` | Dimension | 107 |
| `dim_plan` | Dimension | 8 |
| `dim_issue` | Dimension | 16 |
| `fact_transaction_activity` | Fact | 168 |
| `fact_support_activity` | Fact | 195 |
| `daily_analytics_summary` | Aggregate | 52 |

All 478 source rows are represented by the subscriber and plan dimensions and the two activity facts. Date and issue dimensions and daily summary rows are derived, so the combined warehouse row count is not expected to equal 478.

## Project Structure

```text
ETL_CIGNALCARE_PIPELINE-GROUP10/
├── assets/                        # Original logos and rendered figures
├── docs/
│   ├── extraction/                 # Lab 3 contracts, validation and evidence
│   ├── transformation/             # Lab 4 rules, acceptance and handover
│   ├── loading/                    # Lab 5 loading specifications and results
│   ├── analytics-snapshot.md
│   ├── architecture-reconciliation.md
│   ├── windows-scheduling.md
│   └── final-compliance-audit.md
├── orchestration/
│   └── dags/cignalcare_etl.py       # Airflow definitions
├── pipeline/
│   ├── extraction/                 # Original and controlled extractors
│   ├── transformation/             # S-01 and dimensional snapshot mapping
│   ├── loading/                    # PostgreSQL schema and approved loaders
│   ├── analytics_report.py         # Read-only S-01 analytics
│   ├── run_analytics_stage.py      # Stage bridge
│   ├── run_batch.py                # Controlled S-01 runner
│   ├── run_scheduled.py            # Approved S-01 package queue
│   └── run_windows_batch.py        # Four-stage orchestration
├── tests/                          # Regression test suite
├── .env.example                    # Configuration template (no credentials)
├── .gitignore
├── requirements.txt
└── README.md
```

Authorized input files and runtime evidence are maintained locally. The existing tracked historical CSV requires an authorization and privacy review before wider distribution. Do not publish additional raw data or credentials.

## Setup Instructions

From PowerShell on Windows:

```powershell
git clone https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10.git
cd ETL_CIGNALCARE_PIPELINE-GROUP10
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

The verified Windows environment uses Python 3.13 and PostgreSQL 17. Configure `WAREHOUSE_DATABASE_URL` for the dedicated local `cignalcare_warehouse` database, using an authorized ETL role. The `DATABASE_URL` setting is only required for authorized live extraction. Never commit `.env`.

**Prerequisites for historical execution:** an existing local PostgreSQL database with the designated schemas and role privileges, plus authorized historical extraction files, log and local readiness evidence. The historical artifacts are not fully included in a clean clone. The database owner must provision the `warehouse` and `analytics` schemas using the [S-01 schema](pipeline/loading/schema.sql) and [analytics schema](pipeline/loading/analytics_schema.sql) as appropriate. See the [loading integration guide](docs/loading/integration.md) and [analytics snapshot specification](docs/analytics-snapshot.md). Do not execute against the operational database.

## How to Run the Pipeline

### Regression tests

```powershell
python -m unittest discover -s tests -v
```

Historical tests require authorized local extraction artifacts. Earlier clean-checkout verification passed 50 tests with two intentional skips at the 52-test checkpoint; the expanded 64-test suite was verified locally, not independently on a fresh checkout.

### Historical transformation and loading

```powershell
python -m pipeline.transformation.transform_snapshot --source historical
```

Use the generated approved handover path in the next command:

```powershell
python -m pipeline.loading.load_snapshot --handover "PATH_TO_HANDOVER_JSON" --execute
```

### Run the complete historical demonstration

After an approved historical snapshot has been initialized in the local analytics schema:

```powershell
python -m pipeline.run_windows_batch --mode historical
```

The runner validates historical inputs, transforms them, loads approved outputs and verifies analytics. It refuses to replace a current nonhistorical snapshot. No live-source connection is made in this mode.

### Local scheduling

The demonstrated Windows task `CignalCare-ETL-Daily-Demo` is configured for 12:00 AM local time, under the current interactive Windows account, with overlap prevention and a bounded execution time.

```powershell
Get-ScheduledTaskInfo -TaskName "CignalCare-ETL-Daily-Demo"
```

The task must already have been registered on the local computer. See [Windows scheduling](docs/windows-scheduling.md) for the scope and recovery policy. The original Airflow DAGs are retained; see [Airflow orchestration](docs/airflow-orchestration.md) for their current status.

## Business Analytics

| Area | Available indicators |
|---|---|
| Transaction monitoring | Completed prepaid transaction counts and amounts |
| Load request monitoring | Total, paid and completed requests |
| Subscriber support | Ticket volume, resolved and pending tickets |
| Technician activity | Technician-request counts |
| Self-service support | Distinct troubleshooting sessions and resolved sessions |
| Service issues | Incident counts, most frequent daily issues and locations |
| Receiver models | Standardized receiver names and S-01 canonical identifiers |

Only completed prepaid transactions contribute to transaction revenue. The 45 shared transaction/request references observed in the historical profile must not be counted twice as revenue. Load requests remain separate activity records. Daily reporting dates depend on the source timezone convention; the historical data includes demonstration records and should not be treated as independently verified current business performance.

Example read-only report from the local analytics database:

```sql
SELECT summary_date,
       total_transactions,
       total_transaction_amount,
       total_tickets,
       resolved_tickets,
       technician_escalations
FROM analytics.daily_analytics_summary
ORDER BY summary_date;
```

## Latest Verified Batch Results

**Verification date:** December 10, 2026

| Verification | Actual result |
|---|---|
| Historical source coverage | 8/8 tables; 478/478 records represented |
| S-01 original warehouse | 138 records preserved |
| Snapshot load and identical rerun | SUCCESS / SKIPPED_ALREADY_LOADED |
| Financial and daily summary reconciliation | PASS |
| Final local regression | 64 passed, 0 failed, 0 skipped |
| Windows Task Scheduler (manual trigger) | 4/4 stages passed, exit code 0 |
| Scheduled demonstration duration | 3.115 seconds |
| Scheduled execution receipt | `WIN-ETL-044a7f4b8bf74d27a7c2dbeabb413ab8` |
| Transformation lineage | `AN-TRN-6c1c1c2ca4624df5a395c0a6d568ae31` |
| Historical extraction batch | `20261018T170820026121Z` |

See the [final compliance audit](docs/final-compliance-audit.md) for traceability, test scope and evidence references. The schedule was configured for midnight and tested by a manual Task Scheduler trigger; an unattended midnight run has not been established.

## Stage Documentation

| Document | Link |
|---|---|
| Lab 3 — Original extraction documentation | [Extraction documentation](docs/extraction/original-readme.md) |
| Lab 3 — Extraction validation | [Validation results](docs/extraction/extraction-validation-results.md) |
| Lab 3 — Controlled extraction | [Controlled extraction](docs/extraction/controlled-extraction.md) |
| Lab 4 — Transformation | [Transformation documentation](docs/transformation/README.md) |
| Lab 4 — Acceptance and lineage | [Final handover](docs/transformation/final-handover.md) |
| Lab 5 — Loading | [Loading documentation](docs/loading/README.md) |
| Lab 5 — PostgreSQL verification | [Local integration results](docs/loading/local-integration-results.md) |
| Expanded analytical warehouse | [Analytics snapshot](docs/analytics-snapshot.md) |
| Architecture | [Architecture reconciliation](docs/architecture-reconciliation.md) |
| Final compliance | [Final audit](docs/final-compliance-audit.md) |

## Scope and Limitations

- This is a verified historical batch ETL demonstration, not a certified production deployment.
- Windows Task Scheduler is the tested local alternative to Airflow. The Airflow runtime and fresh-source scheduled execution remain unverified. Academic acceptance of this substitution and the full-refresh strategy is pending.
- The new controlled incremental extractor has offline tests; fresh live-source operation, late/backdated changes and deletion reconciliation require further verification.
- The expanded analytics warehouse uses a transactional full snapshot refresh; it does not implement incremental dimensional merge or SCD history. A separate actual rollback fault test was performed for the S-01 loader, not the expanded snapshot.
- Retention, notification and backup procedures remain documented operational policies. Existing tracked historical data requires an authorization/privacy review.
- The results support the Analytics Application presentation and do not certify the separate System Quality Assurance assignment.

---

<p align="center"><strong>CignalCare+ ETL Pipeline • Group 10</strong><br>Analytics Application | Academic Project</p>


Branding assets: original Cignal and Descallar Satellite Services logos from the [CignalCare+ capstone repository](https://github.com/loyddescallar/IT322-Capstone-CignalCare). Diagrams reflect the verified implementation; no raw subscriber records are included in the figures.

---

## System Quality Assurance

[![SQA ETL Unit Tests](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/workflows/sqa.yml/badge.svg)](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48709192853)

The SQA final project is based on the same ETL implementation. Verified December 11, 2026 at `07d4d8b`:

| Verification | Recorded result |
|---|---|
| Mandatory cases | 19/19 passed |
| Dedicated unit suite | 22/22 passed |
| Complete local regression | 76/76 passed |
| Synthetic success dataset | 15 source rows; PHP 250.00 reconciled; rerun skipped |
| Synthetic failure dataset | 1 of 2 S-01 rows quarantined; MANUAL_REVIEW; no downstream load |
| Confirmed defect | EX-03 integer identifier validation; corrected and retested |
| Remote CI | Dedicated and retained regression steps passed |

The 64-test Analytics Application result above remains its original historical checkpoint. The SQA regression extends that baseline; the unit suite is independent of actual source systems and target databases. The dataset demonstrations use separate synthetic PostgreSQL storage.

```powershell
python scripts/run_sqa_tests.py
```

Documentation: [19-case matrix](docs/sqa/requirements-matrix.md) · [Execution evidence](docs/sqa/execution-evidence.md) · [Presentation guide](docs/sqa/presentation-guide.md) · [Contribution review](docs/sqa/contribution-review.md).

Human author names recorded by project-lead attestation for all three dedicated SQA modules; individual commit evidence remains separate. Final revision CI and manual merge remain outstanding. The documented Analytics Application live-source, scheduling and data privacy limitations are unchanged.

## Read-only Business Dashboard (BAT 405 Final Audit)

Generate an offline interactive HTML report using the actual committed local analytics snapshot:

```powershell
python scripts/business_dashboard.py --open
```

The dashboard displays completed revenue, transaction counts, service workload, daily trends and date filtering, using a guarded read-only PostgreSQL transaction. The output and its receipt remain local under `state/final_dashboard/`. Historical demonstration data must not be represented as independently verified current business performance.

See the [24-criterion final audit](docs/bat405-final-audit.md) and [Stage 3 follow-up issue templates](docs/bat405-final-issue-templates.md) for scope and open requirements.
