# SQA final presentation and demonstration

## Evidence baseline

- Verified local checkpoint: `07d4d8b`, December 11, 2026.
- Mandatory cases: 19/19 PASS; dedicated suite: 22/22 PASS; full local regression: 76/76 PASS.
- GitHub Actions run [48709192853](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48709192853): both dedicated and retained regression steps succeeded. The retained suite allows skips for unavailable historical artifacts; the dedicated suite allows none.
- Unit testing uses synthetic inputs and mocked source/database dependencies. The separate integration demonstration uses a dedicated synthetic PostgreSQL database, not the operational or Analytics Application warehouse.

## Suggested presentation sequence

### 1. Loyd — extraction (EX-01 to EX-05)

Explain the ETL source contract, mocked retrieval, zero tolerance for missing primary keys, integer identifier consistency, valid extraction and the distinction between a truly empty source and a missing expected row. Show the confirmed EX-03 failure (`ValueError not raised`), the scoped correction and passing retest. Explain that a valid incremental run with no changes is not a defect.

### 2. Maricar — transformation (TR-01 to TR-05)

Explain preserved original values, standardized receiver names and canonical IDs, quarantine for unusable model names, exact monetary conversion, timestamp normalization and invalid data handling. Demonstrate the existing S-01 acceptance threshold: below or equal to 1% may be approved if all other checks pass; above 1% requires manual review.

### 3. John Paul — loading (LD-01 to LD-05)

Explain typed data preparation, existing-batch detection, eligible new rows, mocked connection failure and missing/duplicate primary-key validation. Show that these tests do not write to a real database.

### 4. John Mark — TR-06 and LD-06 to LD-08

Explain why duplicate transformation IDs reject the batch rather than silently remove records, how valid rows pass loading validation, and how mocked insertion failure requires rollback while success commits. Show the successful and failed dataset demonstration receipts and CI result.

These are assigned presentation responsibilities, not claims that each person wrote the earlier tests. Each presenter should inspect the code and explain the actual assertions.

## Additional presentation responsibilities

- **Loyd:** introduce the SQA scope, explain EX-03 before/after, run the dedicated suite, and show the regression and CI evidence.
- **John Paul:** explain LD-01–LD-05 and show the successful synthetic snapshot, transformed output and read-only PostgreSQL query results.
- **John Mark:** explain TR-06 and LD-06–LD-08, then show the failed dataset's quarantine, manual-review decision and unchanged warehouse.
- **Maricar:** explain TR-01–TR-05 and the documented transformation rules; review the traceability matrix and evidence.

These are assigned responsibilities, not a statement that these members have already performed or authored the work. Each member must review their assigned code and record their actual contribution before submission.

## Demonstration commands (PowerShell, from repository root)

### Run all independent SQA unit tests

```powershell
python scripts/run_sqa_tests.py
```

Expected: 22 tests, no skips or failures. Full regression, including authorized historical artifacts when available: `python scripts/run_sqa_tests.py --all`.

### Show existing actual integration evidence (no new database)

```powershell
$receiptPath = 'state/sqa_demo/DEMO-56904a59/receipt.json'
$r = Get-Content $receiptPath -Raw | ConvertFrom-Json
$r | ConvertTo-Json -Depth 10
$folder = $r.success.transformed_directory
Import-Csv (Join-Path $folder 'fact_transaction_activity.csv') | Format-Table -AutoSize
Import-Csv (Join-Path $folder 'daily_analytics_summary.csv') | Format-Table -AutoSize
Import-Csv $r.failure.quarantine | Format-List
```

The recorded successful snapshot contains 15 source records, 7 analytical tables, PHP 250.00 completed transaction revenue, and one audit record. The same approved handover rerun was skipped. The failure dataset had 15 source rows, of which 2 were S-01 inputs and 1 was quarantined (50% of S-01 inputs); the S-01 decision was MANUAL_REVIEW and loading was not invoked. The prior successful snapshot was preserved.

### Display actual loaded PostgreSQL rows

Use pgAdmin to connect to localhost and select **cignalcare_sqa_demo_56904a59**, not the historical warehouse. Run the following read-only SQL. The administrator credential is entered locally only, never in the report. Alternatively use an authorized read-only connection to the same demo database.

```sql
BEGIN READ ONLY;
SELECT current_database();
SELECT source_type, source_record_id, amount, activity_status, is_completed
FROM analytics.fact_transaction_activity ORDER BY source_type, source_record_id;
SELECT summary_date, total_transactions, total_transaction_amount,
       total_load_requests, total_tickets, troubleshooting_sessions
FROM analytics.daily_analytics_summary ORDER BY summary_date;
SELECT SUM(total_transaction_amount) AS completed_transaction_revenue
FROM analytics.daily_analytics_summary;
SELECT c.run_id, a.batch_id FROM analytics.current_snapshot c
JOIN analytics.snapshot_audit a USING (run_id);
COMMIT;
```

The historical verification receipt and synthetic artifacts are ignored local files. If unavailable, reproduce using `python scripts/sqa_demo.py` with local administrator authorization; it creates a NEW isolated synthetic database each time. Use the new receipt and database name, not the old values. Do not run against Supabase or the historical warehouse.

### CI evidence

Open [the verified workflow](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48709192853) and show the green dedicated and regression steps. For the final revision, inspect its own workflow result before merging.

## Evidence capture checklist

- [ ] Dedicated 22-test terminal result
- [ ] EX-03 before/after evidence from actual local output
- [ ] Successful dataset approval, transformation and load receipt
- [ ] Transformed CSV and actual read-only PostgreSQL query result
- [ ] Failed dataset quarantine, MANUAL_REVIEW and unchanged warehouse receipt
- [ ] Green GitHub Actions workflow
- [ ] Actual individual contributor reviews and author headers
- [ ] Final PR with passing checks

Capture actual screens; do not fabricate screenshots or results. A deliberately rejected input is an expected successful test outcome, not a defect in the pipeline. Do not expose credentials or historical customer records.
