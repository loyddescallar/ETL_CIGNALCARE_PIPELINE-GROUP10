# Architecture Reconciliation

## Original Lab 2 Design

The proposed pipeline uses PostgreSQL, Apache Airflow,
SQL transformations, dimensional tables, and daily
midnight execution.

## Current Implementation

| Component | Implemented status |
|---|---|
| Source | Supabase PostgreSQL |
| Extraction | Eight operational tables |
| Historical extraction | 478 records |
| Transformation | Python S-01 |
| Loading | PostgreSQL incremental insert-only |
| Warehouse schema | warehouse |
| Validated loaded records | 138 troubleshooting outcomes |
| Coordination | Controlled Python batch runner |
| Scheduling | Not yet activated |

## Scope Boundary

Only the approved S-01 troubleshooting dataset has
completed the demonstrated transformation-to-load cycle.

The remaining seven extracted datasets, dimensional model,
transaction analytics and production scheduling are not
represented as completed functionality.

## Execution

Verify a previously approved historical extraction:

    python -m pipeline.run_batch --historical

Execute against the dedicated local warehouse:

    python -m pipeline.run_batch --historical --execute

New batches require reviewer-approved extraction metadata.
A failed or held transformation stops downstream loading.

This runner does not perform fresh source extraction or
advance extraction watermarks.

## Outstanding Architecture Decisions

The team must reconcile the implemented architecture with
the original Lab 2 design before final academic submission.

Daily source extraction scheduling requires validated
incremental acceptance and safe watermark recovery.

## Local Scheduling Adapter

The scheduled runner processes reviewer-approved extraction
packages placed in state/scheduled/inbox.

    python -m pipeline.run_scheduled --execute

Successful packages move to processed. Failed packages move
to held for manual investigation. Interrupted packages remain
in processing and require operator review. Empty queues
perform no database operations.

Windows Task Scheduler is proposed for daily local execution.
The original Airflow design remains subject to team approval.
Fresh source extraction is not automated by this adapter.
