# Controlled Batch Execution Results

| Verification | Actual result |
|---|---|
| Combined regression tests | 51/51 PASS |
| Historical transformation | 138/138 |
| Warehouse reconciliation | PASS |
| Approved queue package | PROCESSED |
| Unapproved queue package | HELD |
| Warehouse records before | 138 |
| Warehouse records after | 138 |
| Successful database audit entries | 1 |
| Duplicate insertions | 0 |

## Analytics Results

- Troubleshooting records: 138
- Canonical receiver models: 6
- Steps completed: 260
- Total steps: 548
- Aggregate step completion: 47.45%

## Limitations

The queue integration test used the local PostgreSQL
warehouse and previously approved historical input.
Automatic fresh source extraction was not performed.
Windows Task Scheduler activation remains pending.
