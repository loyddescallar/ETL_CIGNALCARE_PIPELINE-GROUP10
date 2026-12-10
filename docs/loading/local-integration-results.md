# Local Warehouse Integration Results

## Environment

- PostgreSQL: 17.12
- Database: cignalcare_warehouse
- Load version: L05-v1.0.1
- Scope: S-01 troubleshooting outcomes

## Historical Load

| Metric | Actual result |
|---|---|
| Records received | 138 |
| Records loaded | 138 |
| Duplicate records | 0 |
| Rejected records | 0 |
| Canonical models | 6 |
| Steps completed | 260 |
| Total steps | 548 |
| Duplicate rerun | SKIPPED_ALREADY_LOADED |
| Target columns and data types | PASS |
| Audit column names and order | PASS |
| Primary keys | PASS |
| SELECT and INSERT privileges | PASS |
| Batch index | PASS |

## Actual Rollback Test

| Metric | Actual result |
|---|---|
| Synthetic records received | 2 |
| PostgreSQL error code | 23514 |
| Committed synthetic records | 0 |
| Rejected records | 2 |
| Warehouse records before test | 138 |
| Warehouse records after test | 138 |
| Successful audit entries | 1 |
| Rollback verification | PASS |

The synthetic failure test intentionally bypassed the
approval adapter to exercise database transaction rollback.
The historical warehouse batch remained unchanged.

## Lineage

- Historical batch: 20261018T170820026121Z
- Transformation: TRN-20261210T114353306887Z
- Successful load: LOAD-706be5b51a6a47b6be30122903ca332f
- Rollback test run: LOAD-c8465b281f7345d4b17ea0f30e3c26c3

No operational source database writes were performed.
