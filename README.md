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
  <img alt="Verified tests" src="https://img.shields.io/badge/Verified%20local%20tests-76%2F76-success">
</p>

---

> **Live presentation:** Start with the guide immediately below. Follow Demos 1–16 in order. Original technical documentation follows afterward.

## Final Project Demonstration Guide

**BAT 405 — Analytics Application | IT 414 — System Quality Assurance**

This runbook follows the instructor's demonstration instructions: run the entire ETL, identify transformation tables, show loading and handover, identify batch and transformation IDs, explain scheduling and actual-system implementation, explain loading failure handling, show logs, justify source selection, show the dashboard, and then demonstrate SQA. The expected results below are from the local rehearsal on December 13, 2026 (Philippine time); report the actual result of each new execution.

### Demonstration navigation

| Analytics Application | System Quality Assurance |
|---|---|
| [1. Complete ETL](#demo-1-complete-etl) | [11. Unit testing](#demo-11-unit-testing) |
| [2. Transformed tables](#demo-2-transformed-tables) | [12. Test counts](#demo-12-test-counts) |
| [3. Loading and handover](#demo-3-loading-and-handover) | [13. Test implementation](#demo-13-test-implementation) |
| [4. Batch and transformation IDs](#demo-4-batch-and-transformation-ids) | [14. Synthetic datasets](#demo-14-synthetic-datasets) |
| [5. Scheduling](#demo-5-scheduling) | [15. Quarantine and rejection rate](#demo-15-quarantine-and-rejection-rate) |
| [6. Actual-system implementation](#demo-6-actual-system-implementation) | [16. Regression and CI](#demo-16-regression-and-ci) |
| [7. Loading failure](#demo-7-loading-failure) | [Troubleshooting](#demonstration-troubleshooting) |
| [8. Execution logs](#demo-8-execution-logs) | |
| [9. Source selection](#demo-9-source-selection) | |
| [10. Dashboard](#demo-10-dashboard) | |

### Before presenting

Open README.md in VS Code Markdown Preview (Ctrl+Shift+V) and the integrated PowerShell terminal at the repository root. Keep the same terminal throughout Steps 1–10 because variables are reused. Activate the existing virtual environment with `.\.venv\Scripts\Activate.ps1` if needed. Ensure local PostgreSQL is running, the approved historical files and readiness evidence exist, and the initialized historical warehouse is available. A clean clone alone is insufficient. See Setup Instructions in the technical reference below.

In pgAdmin, select the registered local server (CignalCare ETL) → Databases → `cignalcare_warehouse` → right-click → Query Tool. Press F5 to execute SQL. Do not edit records or expose customer-identifying data, `.env`, passwords or connection strings. Ensure the scheduled task exists. Keep the local PostgreSQL administrator password private for the isolated SQA integration demo. Follow course rules for AI assistance and disclosure.

### Demo 1. Complete ETL

**Instructor's instruction:** Run the entire ETL without error.

**Execution — PowerShell:**

```powershell
$run = python -m pipeline.run_windows_batch --mode historical
$exit = $LASTEXITCODE
$run
$exit
```

**Command explanation:** `python -m` executes a Python module. `pipeline.run_windows_batch` controls the four stages. `--mode historical` uses previously extracted and approved local artifacts, not a new Supabase extraction. `$run` stores the printed result and `$exit` captures the process exit code.

**Expected output:** `SCHEDULED_ETL: SUCCESS WIN-ETL-...` and `0`. WIN-ETL is the unique execution identifier. All four stages must pass (see Step 8). Stop if the run fails.

**Recorded terminal output — December 13 rehearsal:**

```text
SCHEDULED_ETL: SUCCESS WIN-ETL-ec3e8a939cba46eea0f3b57dafb66fe6
```

A new run generates a different ID. Exit code 0 is expected (not separately printed in the recorded run).

**Presentation explanation (verbal answer):** “Our historical ETL pipeline completed extraction validation, transformation, loading and final verification successfully.”

**Next action:** Keep the same terminal and proceed to Demo 2.

### Demo 2. Transformed tables

**Instructor's instruction:** Identify the tables produced by transformation.

**Execution — same terminal:**

```powershell
$id = ($run | Select-Object -Last 1).Split(' ')[-1]
$r = Get-Content "state/windows_scheduled/$id.json" -Raw |
    ConvertFrom-Json
$trn = ($r.stages | Where-Object stage -eq "transform").result
$folder = "state/analytics_handover/$trn"
$h = Get-Content "$folder/handover.json" -Raw |
    ConvertFrom-Json
$h.tables.PSObject.Properties |
    Select-Object Name, @{N="Records";E={$_.Value.count}}
```

**Command explanation:** `Select-Object -Last 1` takes the runner's last line; `Split` extracts its final token as `$id`. `Get-Content -Raw` reads the entire JSON receipt and `ConvertFrom-Json` parses it into `$r`. `Where-Object` finds the transformation stage and stores its result in `$trn`. `$folder` points to its handover directory; `$h` stores the metadata. `PSObject.Properties` enumerates its tables, and the calculated `Records` column displays each count. This reads existing outputs; it does not create tables.

**Expected output and meaning:**

| Table | Rows | Purpose |
|---|---:|---|
| `dim_date` | 52 | Reporting dates |
| `dim_subscriber` | 107 | Subscriber attributes |
| `dim_plan` | 8 | Prepaid plan details |
| `dim_issue` | 16 | Standardized support issues |
| `fact_transaction_activity` | 168 | Prepaid transactions and load requests |
| `fact_support_activity` | 195 | Tickets, technician requests, troubleshooting outcomes and incidents |
| `daily_analytics_summary` | 52 | Daily aggregated business metrics |
| **Total** | **598** | |

**Recorded terminal output:**

```text
Name                      Records
----                      -------
dim_date                       52
dim_subscriber                107
dim_plan                        8
dim_issue                      16
fact_transaction_activity     168
fact_support_activity         195
daily_analytics_summary        52
```

These are transformation output counts, not the original source counts.

**Presentation explanation (verbal answer):** “We generated seven analytical tables: four dimensions, two facts and one daily summary, containing 598 analytical rows.” Dimensions describe entities, facts record activities, and the summary aggregates measures.

**Next action:** Open the handover in Demo 3.

### Demo 3. Loading and handover

**Instructor's instruction:** Proceed to loading and show the handover file or table.

**Execution:**

```powershell
code "$folder/handover.json"
```

`code` opens the actual file in VS Code. Inspect `decision`, `batch_id`, `run_id`, `source_counts` and `tables` (counts and hashes). `APPROVED` means eligible for loading, not proof of a committed load by itself.

Switch to the pgAdmin Query Tool for `cignalcare_warehouse`:

```sql
SELECT * FROM analytics.daily_analytics_summary;
```

**Command explanation:** `SELECT` retrieves data, `*` selects all columns, `FROM` identifies the table, and `analytics` is its schema. This is a read-only query. Press F5.

**Expected result:** 52 rows including `summary_date`, `total_transactions`, `total_transaction_amount`, `total_load_requests`, `total_tickets` and `resolved_tickets`. The data were loaded in Step 1. The loader validates the approved handover, stages typed CSV data, refreshes dimensions before facts and summary inside an atomic transaction, reconciles the target and records audit information. Seven analytical tables plus `current_snapshot` and `snapshot_audit` make nine analytics tables.

**What to show:** The APPROVED handover and the pgAdmin result grid showing 52 rows. The complete run in Demo 1 already performed loading. Do not run the separate loading command containing PATH_TO_HANDOVER_JSON from the technical reference.

**Presentation explanation (verbal answer):** “The approved handover contains record counts, integrity metadata and identifiers required for loading. Here are the actual committed analytical records in PostgreSQL.”

**Next action:** Return to the terminal for the current IDs in Demo 4.

### Demo 4. Batch and transformation IDs

**Instructor's instruction:** Show the batch ID and transformation ID.

```powershell
$h | Select-Object batch_id, run_id | Format-List
```

**Command explanation:** `Select-Object` chooses the two metadata properties. `Format-List` displays their names and values. Expected historical batch ID: `20261018T170820026121Z`; transformation ID begins `AN-TRN-` and changes each new transformation.

In pgAdmin (execute separately, or select the statement before F5):

```sql
SELECT * FROM analytics.current_snapshot;
```

```sql
SELECT c.run_id AS transformation_id, a.batch_id
FROM analytics.current_snapshot c
JOIN analytics.snapshot_audit a USING (run_id);
```

**Result interpretation:** The first query shows the singleton current snapshot pointer; the second joins it to audit metadata. Expect one row per query and IDs matching the current handover. Do not reuse old IDs as current ones.

**Recorded identifiers (from the loading receipt, reformatted):**

```text
batch_id              : 20261018T170820026121Z
transformation_run_id : AN-TRN-19deb2f6234041a688747e13f5280049
```

Match the newly generated IDs against the current pgAdmin query, not these earlier example IDs.

**Presentation explanation (verbal answer):** “The Batch ID identifies the original extracted dataset, while the Transformation ID identifies a specific transformation execution. Both support data traceability.”

**Next action:** Return to PowerShell for the scheduler.

### Demo 5. Scheduling

**Instructor's instruction:** Explain when the data is scheduled.

```powershell
Get-ScheduledTask -TaskName "CignalCare-ETL-Daily-Demo" |
    Select-Object -ExpandProperty Triggers
Get-ScheduledTaskInfo -TaskName "CignalCare-ETL-Daily-Demo" |
    Format-List LastRunTime, LastTaskResult, NextRunTime
```

**Command explanation:** `Get-ScheduledTask` reads the registered task. Expanding `Triggers` shows its start boundary and interval. `Get-ScheduledTaskInfo` shows its latest execution and next scheduled time.

**Expected result:** Enabled True; DaysInterval 1 (daily); configured midnight local time; LastTaskResult 0 after a successful invocation. The rehearsal showed a manual trigger on December 13, 2026 at 00:38:20 and next scheduled run December 14 at 00:00. These dates advance; check the actual output.

**Recorded terminal output (selected fields):**

```text
Enabled        : True
StartBoundary  : 2026-12-10T00:00:00+08:00
DaysInterval   : 1
LastRunTime    : 12/13/2026 12:38:20 AM
LastTaskResult : 0
NextRunTime    : 12/14/2026 12:00:00 AM
```

The one-day interval and midnight start define the schedule; zero is the result of the last manually triggered task, not proof of unattended execution.

**Presentation explanation (verbal answer):** “Our ETL is configured to run daily at midnight through Windows Task Scheduler. We verified a manual task trigger with exit code zero; unattended execution is not yet verified.”

**Next action:** Explain the proposed production flow in Demo 6.

### Demo 6. Actual-system implementation

**Instructor's instruction:** Explain how it could be implemented in an actual system. No command required.

```text
Authorized Supabase operational data
    -> scheduled read-only extraction and validation
    -> transformation and approval gate
    -> separate PostgreSQL analytics warehouse
    -> reconciled management dashboard
```

**What to show:** Use the architecture flow above. No terminal command or live-source connection is needed.

**Presentation explanation (verbal answer):** “In an actual production setup, a scheduled service could retrieve authorized operational changes from Supabase, validate and transform them, load approved data to a separate warehouse and refresh reporting daily.”

**Scope:** Current execution uses historical inputs. Live-source and unattended scheduling, late changes and deletion handling, production permissions and monitoring require further verification. Airflow definitions remain but runtime is unverified. Academic acceptance of Windows Task Scheduler and full refresh is pending.

**Next action:** Explain failure handling in Demo 7.

### Demo 7. Loading failure

**Instructor's instruction:** Explain what happens when loading fails. No command required.

| Control | Meaning |
|---|---|
| Pre-load validation | Reject invalid or unapproved handovers before writes |
| Atomic transaction | Staging and refresh are handled as one unit |
| Rollback | Undo uncommitted changes if loading or reconciliation fails |
| Idempotency | Skip the exact already-loaded handover to avoid duplicate committed rows |
| Error logging | Record failure and stop downstream stages |

**What to show:** Explain the controls in the table. Demo 13 later provides mocked rollback evidence (LD-07); Demo 14 demonstrates idempotency on the identical handover.

**Presentation explanation (verbal answer):** “If loading fails, the transaction rolls back uncommitted changes and preserves the previous committed snapshot. We also prevent duplicate loading through idempotency and log errors for investigation.”

**Evidence distinction:** Original S-01 loader rollback was tested, including mocked insertion failure. An actual forced rollback of the expanded snapshot loader has not been established. The failure dataset in Step 14 is blocked before loading, not rolled back.

**Next action:** Show execution receipts in Demo 8.

### Demo 8. Execution logs

**Instructor's instruction:** Show the logs of the run.

```powershell
$r | ConvertTo-Json -Depth 10
```

**Command explanation:** `ConvertTo-Json` renders the saved receipt, including nested stages. Expected status SUCCESS with extract, transform, load and verify each PASS.

```powershell
Get-ChildItem state/analytics_load -Filter *.json |
    ForEach-Object {
        Get-Content $_.FullName -Raw | ConvertFrom-Json
    } |
    Where-Object transformation_run_id -eq $trn |
    Sort-Object finished_at -Descending |
    Select-Object -First 1 |
    ConvertTo-Json -Depth 10
```

**Command explanation:** `Get-ChildItem` lists JSON logs; `ForEach-Object` reads each file; `Where-Object` matches the current transformation; `Sort-Object` sorts newest first; `Select-Object` takes the latest matching receipt; `ConvertTo-Json` displays it.

| Field | Expected historical result | Meaning |
|---|---|---|
| status | SUCCESS | Committed load |
| records_received | 598 | Rows received |
| records_inserted | 598 | Rows inserted during snapshot refresh |
| records_rejected | 0 | No rejected load rows |
| records_already_loaded | 0 | Fresh handover, not a skipped identical rerun |
| pre_load_result | PASS | Initial validation passed |
| post_load_result | PASS | Target reconciliation passed |
| run_id / transformation_run_id / batch_id | Current IDs | Lineage |
| sha256 / version | Recorded values | Handover integrity and loader version |
| started_at / finished_at | UTC timestamps | Execution timing |

**Recorded terminal output (selected JSON fields):**

```json
{
  "status": "SUCCESS",
  "stages": [
    {"stage": "extract", "status": "PASS"},
    {"stage": "transform", "status": "PASS"},
    {"stage": "load", "status": "PASS"},
    {"stage": "verify", "status": "PASS"}
  ]
}
```

```json
{
  "status": "SUCCESS",
  "records_received": 598,
  "records_inserted": 598,
  "records_rejected": 0,
  "records_already_loaded": 0,
  "pre_load_result": "PASS",
  "post_load_result": "PASS"
}
```

These excerpts omit unrelated fields. The commands display the full execution and loading receipts.

**Presentation explanation (verbal answer):** “All four stages passed. The loader received and inserted 598 analytical rows with zero rejections, and both pre-load and post-load checks passed.” Verify these values in the current receipt first.

**Next action:** Display source counts in Demo 9.

### Demo 9. Source selection

**Instructor's instruction:** Explain why these data were selected.

```powershell
$h.source_counts | Format-List
```

**Command explanation:** Reads the eight source counts from the existing handover and displays them as a list.

| Source table | Rows | Business purpose |
|---|---:|---|
| users | 107 | Subscriber analysis |
| prepaid_plans | 8 | Plan analysis |
| prepaid_transactions | 110 | Completed revenue |
| load_requests | 58 | Demand and fulfillment |
| tickets | 37 | Support volume and resolution |
| technician_requests | 19 | Field service workload |
| troubleshoot_outcomes | 138 | Self-service outcomes and receiver standardization |
| support_incidents | 1 | Incident monitoring |
| **Total** | **478** | |

**Result interpretation:** 478 source rows map to subscriber/plan dimensions (107 + 8) and transaction/support facts (168 + 195). Date/issue dimensions and daily summary (52 + 16 + 52) add 120 derived rows, giving 598. This is intentional analytical derivation, not duplicate insertion.

**Recorded terminal output:**

```text
users                 : 107
prepaid_plans         : 8
prepaid_transactions  : 110
load_requests         : 58
tickets               : 37
technician_requests   : 19
troubleshoot_outcomes : 138
support_incidents     : 1
```

**Presentation explanation (verbal answer):** “We selected these eight tables because they represent subscriber management, financial transactions, service demand and customer support performance.”

**Next action:** Generate the dashboard in Demo 10.

### Demo 10. Dashboard

**Instructor's instruction:** Present the dashboard.

```powershell
python scripts/business_dashboard.py --open
```

**Command explanation:** Reads the committed local analytics snapshot in a read-only PostgreSQL transaction, generates HTML under `state/final_dashboard/` and opens the browser. It does not modify the database.

| Expected historical metric | Value |
|---|---:|
| Completed prepaid transaction revenue | PHP 59,650 |
| Completed prepaid transactions | 110 |
| Load requests | 58 |
| Tickets | 37 |
| Resolved tickets | 19 |
| Pending tickets | 18 |
| Reporting dates | 52 |

**Demonstration:** Show KPIs and daily charts; change the date filter, observe changes, then reset. Check the freshly generated report. Only completed prepaid transactions count toward revenue; requests are separate activity records to avoid double counting.

**What to show:** Open the generated browser dashboard and demonstrate its KPIs and date filter. The verified earlier metrics are listed above; the December 13 terminal transcript did not include a fresh dashboard run.

**Presentation explanation (verbal answer):** “The dashboard presents revenue, transaction activity and customer support metrics for management decisions, with date filtering for specific periods. The figures are from our historical academic dataset including demonstration records, not independently verified current business performance.”

Transition to System Quality Assurance.

**Next action:** Return to PowerShell for SQA in Demo 11.

### Demo 11. Unit testing

**Question:** What is the purpose of unit testing?

```powershell
python scripts/run_sqa_tests.py
```

**Command explanation:** Executes Python unittest suites matching `test_*_sqa.py`. The runner blocks unmocked PostgreSQL connections. Controlled inputs and mocked dependencies isolate the functions being tested.

**Expected result:** 22 tests, each `ok`, final `OK`, no skips. An `ok` means the specific assertions passed, not that every defect has been ruled out.

**Recorded terminal output (final summary):**

```text
Ran 22 tests in 0.179s

OK
```

The duration varies. Confirm all cases report ok and no skips.

**Presentation explanation (verbal answer):** “Our unit tests verify that extraction, transformation and loading behave as expected using controlled inputs and mocked dependencies without writing to an actual database.”

**Next action:** Use the same output in Demo 12.

### Demo 12. Test counts

**Question:** How many test cases did you implement? Use Step 11 output, no new command.

| Suite | Required | Implemented |
|---|---:|---:|
| Extraction | 5 | 5 |
| Transformation | 6 | 7 |
| Loading | 8 | 10 |
| **Total** | **19** | **22** |

**What to show:** The same test summary from Demo 11. The 76 total regression tests include these 22, not 76 additional cases.

**Presentation explanation (verbal answer):** “We implemented 19 required cases and three additional cases. All 22 dedicated tests passed during local verification.”

**Next action:** Open the three test files in Demo 13.

### Demo 13. Test implementation

**Question:** How did you perform the tests?

```powershell
code tests/test_extraction_sqa.py tests/test_transformation_sqa.py tests/test_loading_sqa.py
```

**Command explanation:** Opens all three test modules in VS Code. Use Ctrl+F for the requested identifier. Arrange prepares inputs and mocks; Act invokes the function; Assert verifies the result. `assertEqual` compares values, `assertRaises` checks expected exceptions, and mock call assertions verify whether operations occurred.

| Test | Behavior demonstrated |
|---|---|
| EX-01 | Mocked retrieval returns expected rows |
| EX-02 | Missing required keys/watermarks rejected |
| EX-03 | Integer identifier consistency; actual defect corrected and retested |
| EX-04 | Valid extraction passes |
| EX-05 | Missing expected rows rejected; truly empty source distinguished |
| TR-01 | Expected S-01 transformation |
| TR-02 | Missing model quarantined; permitted nullable values retained |
| TR-03 | Type conversion, monetary precision, timestamp normalization |
| TR-04 | Receiver name and canonical identifier standardization |
| TR-05 | Invalid values rejected or quarantined |
| TR-06 | Duplicate output IDs reject the batch, not silently deduplicated |
| LD-01 | Typed row preparation |
| LD-02 | Existing identical batch skipped |
| LD-03 | Eligible new rows identified |
| LD-04 | Mocked connection failure prevents insertion |
| LD-05 | Missing/duplicate identifiers rejected |
| LD-06 | Valid input eligible for load |
| LD-07 | Simulated insertion constraint failure (SQLSTATE 23514), rollback, no commit |
| LD-08 | Successful mocked insertion, expected payload, commit |

Additional cases: S-01 threshold boundary, LD-09 reconciliation failure and LD-10 unlogged existing batch. See the [SQA requirements matrix](docs/sqa/requirements-matrix.md), [execution evidence](docs/sqa/execution-evidence.md) and [contribution review](docs/sqa/contribution-review.md). Show the actual assertions. Loading unit cases exercise the legacy S-01 loader; mixed existing/new rows and silent deduplication are not demonstrated. Passing tests do not guarantee a perfect rubric score. Present actual contributions, not inferred authorship.

**Recorded terminal output examples (abridged):**

```text
test_EX03_data_consistency_validation ... ok
test_TR06_duplicate_record_handling ... ok
test_LD07_insertion_failure_rollback ... ok
test_LD08_successful_database_insertion ... ok
```

Open the actual assertions if asked. EX-03 previously exposed an integer identifier validation defect that was corrected and retested. The current result is the passing retest.

**Presentation explanation (verbal answer):** “We follow Arrange, Act and Assert: prepare the inputs, execute the function and verify whether the actual behavior matches the expected behavior.”

**Next action:** Return to PowerShell for the synthetic datasets in Demo 14.

### Demo 14. Synthetic datasets

**Question:** What is the difference between the successful and failure datasets?

```powershell
Import-Csv tests/fixtures/sqa_demo/success/troubleshoot_outcomes.csv |
    Format-Table id, model_name, outcome
Import-Csv tests/fixtures/sqa_demo/failure/troubleshoot_outcomes.csv |
    Format-Table id, model_name, outcome
```

**Command explanation:** `Import-Csv` reads input fixtures; `Format-Table` displays selected columns. The valid DEMO-T2 model is Samsung HD; the invalid DEMO-T2 model is blank. DEMO-T1 has Pace HD in both.

```powershell
python scripts/sqa_demo.py
```

**Command explanation:** Provisions a new isolated synthetic PostgreSQL database and runs both scenarios. Enter the authorized local administrator password privately. Never use production credentials. Each run generates a new database and receipt; use the printed evidence path.

| Result | Successful dataset | Failure dataset |
|---|---|---|
| Source records across eight tables | 15 | 15 |
| S-01 input / output / rejected | 2 / 2 / 0 | 2 / 1 / 1 |
| Validation | PASS | PASS (rejected row accounted for) |
| Acceptance | APPROVED | MANUAL_REVIEW |
| Ready for Load | True | False |
| Loading | SUCCESS | Not invoked |
| Rejection rate | 0% | 50% |
| Warehouse revenue | PHP 250 | Prior PHP 250 unchanged |

**Result interpretation:** `SKIPPED_ALREADY_LOADED` for the identical approved handover demonstrates idempotency. `FAILED_EXPECTED` is the expected invalid-input outcome; the overall demonstration should report SUCCESS and both scenarios verified. The failed dataset never reaches loading.

**Recorded fixture and terminal excerpts:**

```text
Successful fixture:
DEMO-T1 Pace  HD   resolved
DEMO-T2 Samsung HD started

Failure fixture:
DEMO-T1 Pace  HD   resolved
DEMO-T2            started
```

```text
ANALYTICS LOAD: SUCCESS
ANALYTICS LOAD: SKIPPED_ALREADY_LOADED
SUCCESS DATASET: PASS; source=15; revenue=250.00; idempotent rerun PASS
FAILURE DATASET: EXPECTED REJECTION; 1/2 quarantined; downstream load blocked; warehouse unchanged
```

The first rehearsal invocation stopped with OperationalError; the second invocation succeeded. That first error was not an intentionally injected test.

**Presentation explanation (verbal answer):** “Dataset A completes the full pipeline, including an idempotent rerun. Dataset B has a missing model name, so the acceptance gate blocks loading and preserves the prior committed warehouse.”

**Next action:** Use the successful receipt in Demo 15.

### Demo 15. Quarantine and rejection rate

**Question:** Why is the rejection rate 50%, and where is the rejected row?

```powershell
$d = Get-ChildItem state/sqa_demo -Recurse -Filter receipt.json |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1 |
    Get-Content -Raw | ConvertFrom-Json
$d.status
$d.database
```

**Command explanation:** Recursively searches demonstration receipts, sorts newest first and parses the latest. Confirm status SUCCESS and that the database matches the just-completed run. Otherwise use the explicit successful evidence path printed by the script.

```powershell
Import-Csv (Join-Path $d.success.transformed_directory "fact_transaction_activity.csv") |
    Format-Table -AutoSize
Import-Csv $d.failure.quarantine | Format-List
$d | ConvertTo-Json -Depth 10
```

**Command explanation:** `Join-Path` constructs the successful CSV path; `Import-Csv` displays transformed facts and the quarantine record. The JSON receipt shows acceptance, rerun status and warehouse preservation.

**Expected output:** Two completed prepaid transactions (PHP 100 and 150) and two separate load request activity rows. Only prepaid transactions contribute to PHP 250 revenue. DEMO-T2 is quarantined because blank `model_name` prevents generation of a canonical model identifier (S-01). The receipt shows `downstream_load_invoked: false` and `warehouse_unchanged: true`.

**Calculation:** 1 rejected / 2 S-01 inputs × 100 = 50%. The S-01 threshold is 1%; at or below it may qualify if other checks pass and eligible rows remain; above it requires manual review. The expanded analytical handover requires zero S-01 rejections.

**Recorded transformed output (selected columns):**

```text
source_type          source_record_id amount activity_status
prepaid_transactions 1                100.00 completed
prepaid_transactions 2                150.00 completed
load_requests        1                100.00 completed
load_requests        2                150.00 received
```

**Recorded quarantine output (selected fields):**

```text
id               : DEMO-T2
model_name       :
rejection_rule   : S-01
rejection_reason : model_name is blank and a canonical model identifier cannot be generated.
```

The receipt confirms the committed revenue remained PHP 250 and downstream loading was not invoked for the invalid dataset.

**Presentation explanation (verbal answer):** “One out of two S-01 inputs was quarantined, yielding 50%, which exceeds our 1% threshold. Loading was blocked before database writes; this is not a rollback demonstration.”

**Next action:** Run full regression in Demo 16.

### Demo 16. Regression and CI

**Question:** What were the final testing results?

```powershell
python scripts/run_sqa_tests.py --all
```

**Command explanation:** `--all` discovers all retained test modules, not only dedicated SQA. Authorized local historical files are needed for the historical tests. Read actual counts, errors, failures and skips.

**Expected on the prepared local machine:** `Ran 76 tests`, `OK`, no skips. Open the [verified GitHub Actions run](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48999885234) as separate CI evidence; CI may skip unavailable historical tests. Check the latest revision's own workflow before reporting its status.

**Recorded terminal output:**

```text
Ran 76 tests in 0.705s

OK
```

Check the actual local count and no skips. Remote CI is separate evidence.

**Presentation explanation (verbal answer):** “Our local verification passed 22 dedicated tests and 76 total regression tests. Both synthetic integration scenarios produced the expected results. These verify the tested behaviors, not every production scenario.”

**Next action:** Show CI and conclude the presentation.

### Recorded rehearsal baseline

Results below are from the project lead's terminal on December 13, 2026 (Philippine time; receipt timestamps are UTC). This newer rehearsal supplements rather than replaces earlier documented checkpoints.

| Evidence | Recorded result |
|---|---|
| Historical ETL | SUCCESS, 4/4 stages PASS, 2.34 seconds |
| Source / analytical records | 478 / 598 |
| Load | 598 received, 598 inserted, 0 rejected; pre/post PASS |
| Historical batch | `20261018T170820026121Z` |
| Overall run | `WIN-ETL-ec3e8a939cba46eea0f3b57dafb66fe6` |
| Transformation | `AN-TRN-19deb2f6234041a688747e13f5280049` |
| Loading | `AN-LOAD-d331708217124cedba6a800c08d01ec7` |
| Dedicated SQA | 22 passed in 0.179 seconds |
| Full regression | 76 passed in 0.705 seconds |
| Synthetic integration | First attempt OperationalError; successful second attempt, both scenarios verified |
| Successful synthetic receipt | `state/sqa_demo/DEMO-f1c08a00/receipt.json` |

The dashboard was verified in an earlier rehearsal; its execution output is absent from this specific transcript. Regenerate and inspect it during presentation. Receipt paths and run IDs above are historical examples; use the newly generated IDs and actual output.

### Demonstration troubleshooting

| Symptom | Response |
|---|---|
| Missing PowerShell variables | Keep the same terminal; if lost, repeat Steps 1–2 after confirming prerequisites |
| SCHEDULED_ETL: FAILED | Stop and inspect the receipt's active_stage and error_type; do not report success |
| pgAdmin relation does not exist | Run `SELECT current_database();`, choose cignalcare_warehouse instead of postgres, retry the read-only query |
| Task missing or nonzero result | Check registered task and prerequisites; do not claim unattended success |
| OperationalError in sqa_demo.py | Check local PostgreSQL service and authorized password; exact cause of first rehearsal error was not established |
| Latest synthetic receipt failed | Use the explicit successful evidence path for the correct run; do not present stale results as current |
| Tests fail or skip | Inspect the failing test and prerequisites; report actual results |
| Dashboard stale | Regenerate from the local warehouse and inspect current snapshot and date filters |

**Presentation sequence:** ETL → transformed tables → handover and PostgreSQL → IDs → schedule and actual-system design → failure handling → logs → source selection → dashboard → SQA tests → test implementation → two synthetic datasets → quarantine → regression and CI.

Use this guide as technical reference. Do not display credentials or historical customer records. Follow instructor requirements for independent explanation and AI-use disclosure.

---

## Technical Reference — Existing Project Documentation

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

> **Technical reference only:** Follow Demos 1–16 above for the live presentation. The separate transformation/loading commands below are development alternatives, not extra presentation steps. Replace placeholders with actual generated paths.

### Regression tests

```powershell
python -m unittest discover -s tests -v
```

Historical tests require authorized local extraction artifacts. Earlier clean-checkout verification passed 50 tests with two intentional skips at the 52-test checkpoint; the expanded 64-test suite was verified locally, not independently on a fresh checkout.

### Historical transformation and loading

```powershell
python -m pipeline.transformation.transform_snapshot --source historical
```

For this separate development workflow only, copy the actual path printed after `APPROVED ANALYTICS HANDOVER:` by the immediately preceding transformation. Paste the path without surrounding quotes when prompted. Do not run this again after Demo 1.

```powershell
$handover = Read-Host "Paste the generated handover.json path"
if (!(Test-Path -LiteralPath $handover -PathType Leaf)) {
    throw "Handover file not found. Use the actual generated path."
}
python -m pipeline.loading.load_snapshot --handover $handover --execute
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

## Earlier Verified Batch Results (December 10 Checkpoint)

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

Human author names recorded by project-lead attestation for all three dedicated SQA modules; individual commit evidence remains separate. At this December 11 checkpoint, final revision CI and manual merge were still outstanding. See Demo 16 for the later verified CI reference. The documented Analytics Application live-source, scheduling and data privacy limitations are unchanged.

## Read-only Business Dashboard (BAT 405 Final Audit)

Generate an offline interactive HTML report using the actual committed local analytics snapshot:

```powershell
python scripts/business_dashboard.py --open
```

The dashboard displays completed revenue, transaction counts, service workload, daily trends and date filtering, using a guarded read-only PostgreSQL transaction. The output and its receipt remain local under `state/final_dashboard/`. Historical demonstration data must not be represented as independently verified current business performance.

See the [24-criterion final audit](docs/bat405-final-audit.md) and [Stage 3 follow-up issue templates](docs/bat405-final-issue-templates.md) for scope and open requirements.
