# SQA verified local execution evidence

Baseline: `33fbc6f`. Execution evidence supplied by the local operator on December 11, 2026.

## Unit and regression results

- Dedicated unit suite: 22/22 passed (19 mandatory cases plus three additional test methods).
- Complete local regression: 76/76 passed, no skips or failures.
- Unmocked PostgreSQL connection guard used in the final regression runner. Historical artifact tests remain classified separately from the independent mandatory suite.
- EX-03 reproduced before correction: `AssertionError: ValueError not raised`. Integer primary-key format validation was added to controlled extraction; the retest passed. Existing text IDs and nullable non-key values remain supported.

## Separate synthetic integration demonstration

| Evidence | Dataset A | Dataset B |
|---|---|---|
| Input | 15 rows / eight tables | 15 rows / eight tables |
| Extraction batch | `20261211T035102Z-ded82d8eb2a3` | `20261211T035103Z-0533d2d218d4` |
| S-01 | 2 retained, 0 rejected | 1 retained, 1 quarantined (50%) |
| Acceptance | APPROVED | MANUAL_REVIEW |
| Load | SUCCESS; rerun skipped | Not invoked |
| Warehouse revenue | PHP 250.00 | Unchanged |

The failure is intentional and satisfies the expected behavior: no invalid snapshot is published. The successful snapshot remains current. The demonstration database is local and separate from the historical warehouse. Successful transformation ID: `AN-TRN-40e49565b8974463923cfe535981253a`. Receipt SHA-256: `88e69ba8ecd96de256a9516d2864a5eba78cf21bb8e9861b44346cd98175e75e`. Actual local evidence and credentials are not committed. The committed fixtures contain synthetic data only.

## CI and submission boundary

GitHub Actions run [48709192853](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48709192853) completed successfully at checkpoint `07d4d8b`. Both the dedicated and retained regression steps passed. The final documentation revision requires its own CI check before merge. The expanded clean-checkout suite may skip two historical tests requiring authorized local artifacts. The independent 22-test suite must pass without skips. Human author names recorded by project-lead attestation for all three dedicated SQA modules; individual commit evidence remains separate. See [contributor review](contribution-review.md). AI assistance remains disclosed.

Latest previously verified CI: [run 48710567486](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48710567486) at `585c474` (success).
