# SQA contributor review and authorship

The project lead approved the closest equal allocation (5–5–5–4) of the 19 required cases. Assignment does not establish authorship. New extraction and transformation files began as AI-assisted drafts. Current author entries are based on the project lead's explicit confirmation, not the assigned case distribution. The earlier loading attribution remains available in Git history. The professor requires the actual author, date, suite and description in every submitted unit-test file.

| Assigned reviewer | Required cases | Count | Actual contribution / commit | Confirmation |
|---|---|---:|---|---|
| Loyd | EX-01–EX-05 | 5 | 07d4d8b and 19a8993: integration and documentation; local execution evidence supplied | Repository attribution verified; assigned-case review or contribution reported by lead; see author table |
| Maricar | TR-01–TR-05 | 5 | Assigned-case review or contribution reported by lead | Lead attestation; individual commit not verified |
| John Paul | LD-01–LD-05 | 5 | Assigned-case review or contribution reported by lead | Lead attestation; individual commit not verified |
| John Mark | TR-06, LD-06–LD-08 | 4 | Assigned-case review or contribution reported by lead | Lead attestation; individual commit not verified |

## Approved additional responsibilities

The mandatory distribution remains 5–5–5–4. Additional responsibilities reflect project coordination and review assignments, not proof of completed work or authorship.

| Member | GitHub account | Mandatory cases | Additional assigned responsibilities |
|---|---|---|---|
| Loyd Kristian G. Descallar | `loyddescallar` | EX-01–EX-05 (5) | SQA lead; defect correction coordination; test integration; CI; regression verification; release coordination |
| John Paul S. Bello | `Johnpaul627` | LD-01–LD-05 (5) | Loading validation; successful dataset demonstration and output review |
| John Mark Jebulan | `johnmarkjebulan` | TR-06, LD-06–LD-08 (4) | Duplicate validation; rollback; failed dataset demonstration and quarantine review |
| Maricar R. Delos Santos | `MaricarDLosSntos2` | TR-01–TR-05 (5) | Transformation testing; documentation review |

## Verified project-lead repository evidence

The following GitHub commits are attributed to `loyddescallar`; the operator also supplied actual local execution output. These establish repository integration and execution evidence, not sole code authorship. New tests were AI-assisted drafts.

| Verified evidence | Scope |
|---|---|
| [07d4d8b](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/commit/07d4d8be12550b0c59906676b18b9de5865a24e4) | Unit-test integration, EX-03 correction, synthetic demonstration fixtures and CI configuration |
| [19a8993](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/commit/19a8993f4ea7d21cdcdb2ee208e23a5c0117eea8) | Verified result documentation and presentation guide |
| [CI run 48710027564](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48710027564) | Successful remote workflow for the documentation checkpoint |

The project lead reports that all members genuinely reviewed or contributed to their assigned SQA cases. This is a lead attestation, not an independently verified individual commit record. The author entries below identify only the actual human code authors reported by the lead. Assigned responsibilities, previous ETL links and the lead's commits are not authorship evidence for other members.

## Required review procedure

1. Each member opens their assigned methods in `tests/test_extraction_sqa.py`, `tests/test_transformation_sqa.py` or `tests/test_loading_sqa.py` and independently explains the inputs, expected behavior and assertions.
2. Each member performs a genuine code contribution or review; record the specific change or review, actual date and corresponding commit/PR where applicable. A review alone is not code authorship.
3. Record actual authors (and AI assistance where applicable) in the submitted test headers. Where several contributors wrote a file, list their actual contributions or split by contributor if needed. Retain prior genuine attribution and use the actual writing/revision date, not a fabricated date.
4. Run `python scripts/run_sqa_tests.py`; investigate any failure, and do not change a valid expectation just to make it pass.
5. Verify final contributor records and remote CI before the manual PR merge. If a member cannot confirm contribution or authorship, disclose that gap rather than mark it complete.

Existing supplemental regression tests are retained; if submitted as part of the unit-test deliverable, they also require genuine author header review. The 19-case allocation excludes the three supplemental dedicated methods.

## Final review checkpoint — 2026-12-11

Human author names recorded by project-lead attestation for all three dedicated SQA modules; individual commit evidence remains separate.

| Suite | Test file | Actual author(s) reported | Writing date | Status |
|---|---|---|---|---|
| Extraction | `tests/test_extraction_sqa.py` | Loyd Kristian G. Descallar | 2026-12-11 | Lead-confirmed |
| Transformation | `tests/test_transformation_sqa.py` | John Mark Angelo Jebulan | 2026-12-11 | Lead-confirmed |
| Loading | `tests/test_loading_sqa.py` | John Paul Bello | 2026-11-28 | Lead-confirmed |

The equal 5–5–5–4 mandatory allocation is unchanged. The three dedicated SQA files are the submitted unit-test suites; the older regression modules are retained as supplemental repository evidence and are not reattributed here.

Verified prior CI: [585c474](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48710567486). This revision requires its own passing CI before the manual merge.
