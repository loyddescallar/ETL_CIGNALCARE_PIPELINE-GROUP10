# SQA requirements and verified test results

Baseline: `33fbc6f` (finalized Analytics Application repository). Scope: professor's `final_project_sqa.pdf`, 19 mandatory cases. All required SQA tests use synthetic data and mock external database/source dependencies. The SQA test command excludes historical-data regression cases and integration demonstrations.

| Case | Requirement | Test module / method prefix | Function / rule | Expected behavior | Assigned reviewer | Recorded result |
|---|---|---|---|---|---|---|
| EX-01 | Successful retrieval | test_extraction_sqa / test_EX01 | controlled_extraction.extract_one | Preserve source values and row count; mocked cursor; isolate validator | Loyd | PASS |
| EX-02 | Completeness | test_extraction_sqa / test_EX02 | validate_artifact, extract_one | Zero missing primary keys; nullable values preserved; null watermark fails | Loyd | PASS |
| EX-03 | Consistency | test_extraction_sqa / test_EX03 | extract_one, validate_artifact | Date in integer ID rejected; defect regression | Loyd | PASS |
| EX-04 | Valid extraction | test_extraction_sqa / test_EX04 | extract_one | Valid CSV, hash, counts and checkpoint candidate | Loyd | PASS |
| EX-05 | Empty source | test_extraction_sqa / test_EX05 | extract_one | Missing expected records rejected; true empty/unchanged incremental result NO_WORK | Loyd | PASS |
| TR-01 | Successful transformation | test_transformation_sqa / test_TR01 | transform_s01.transform_rows, validate_transformation | Expected model fields, original source unchanged | Maricar | PASS |
| TR-02 | Missing values | test_transformation_sqa / test_TR02 | transform_rows | Blank model name quarantined; optional field preserved | Maricar | PASS |
| TR-03 | Type conversion | test_transformation_sqa / test_TR03 | transform_snapshot.amount, money, timestamp | Exact centavos and UTC normalization | Maricar | PASS |
| TR-04 | Standardization | test_transformation_sqa / test_TR04 | normalize_model_name, canonical_model_id, norm | NFKC, whitespace, canonical ID and normalized status | Maricar | PASS |
| TR-05 | Invalid data | test_transformation_sqa / test_TR05 | amount, transform_rows, decide | Invalid amount rejected; unusable model quarantined | Maricar | PASS |
| TR-06 | Duplicates | test_transformation_sqa / test_TR06 | validate_transformation, decide | Critical duplicate validation fails; no approved handover | John Mark | PASS |
| LD-01 | Loading preparation | test_loading_sqa / test_LD01 | Existing S-01 loader validation | Expected typed rows | John Paul | PASS |
| LD-02 | Existing records | test_loading_sqa / test_LD02 | Existing loader rerun guard | Existing batch skipped | John Paul | PASS |
| LD-03 | New records | test_loading_sqa / test_LD03 | Existing loader insertion | New rows eligible | John Paul | PASS |
| LD-04 | Connection error | test_loading_sqa / test_LD04 | Existing loader error handling | Failed connection reported, no insertion | John Paul | PASS |
| LD-05 | Data integrity | test_loading_sqa / test_LD05 | Existing loader validation | Duplicate/missing identifiers rejected | John Paul | PASS |
| LD-06 | Valid load | test_loading_sqa / test_LD06 | Existing loader validation | Valid rows accepted | John Mark | PASS |
| LD-07 | Loading failure | test_loading_sqa / test_LD07 | Existing loader transaction | Mocked insert failure calls rollback | John Mark | PASS |
| LD-08 | Successful insertion | test_loading_sqa / test_LD08 | Existing loader transaction | Expected insertion and commit interactions | John Mark | PASS |

Additional cases: S-01 rejection threshold below/exactly/above 1%; invalid validation and unreconciled counts; existing LD-09 and LD-10. Duplicate transformation rows are rejected at the batch acceptance boundary, not silently removed. Empty extraction does not imply a missing required record if the source count is also zero. Extraction has zero tolerance for missing primary keys, not an invented general missing-value percentage.

## Single-command unit suite

```powershell
python -m unittest discover -s tests -p "test_*_sqa.py" -v
```

## Approved assignment (not a contribution claim)

| Assigned reviewer | Assigned cases | Count |
|---|---|---:|
| Loyd | EX-01–EX-05 | 5 |
| Maricar | TR-01–TR-05 | 5 |
| John Paul | LD-01–LD-05 | 5 |
| John Mark | TR-06, LD-06–LD-08 | 4 |

New files are AI-assisted drafts. Each actual contributor must review, implement or revise their assigned cases, verify expected behavior and record their genuine contribution. Replace pending author headers with confirmed author names and actual dates; split files by contributor as appropriate. Existing loading authorship header requires confirmation, not automatic reassignment. Do not backdate or invent contributions.

See [approved additional responsibilities and verified lead commits](contribution-review.md#approved-additional-responsibilities). Mandatory case assignment remains unchanged. Human author names recorded by project-lead attestation for all three dedicated SQA modules; individual commit evidence remains separate.

## Evidence and limitations

Actual local execution on December 11, 2026: all 19 mandatory cases passed as part of the 22-test dedicated suite; the complete 76-test local regression passed. EX-03 failed before the scoped correction and passed afterward. Both synthetic integration demonstrations passed their expected outcomes. The remote CI workflow passed both testing steps at checkpoint `07d4d8b`: [run 48709192853](https://github.com/loyddescallar/ETL_CIGNALCARE_PIPELINE-GROUP10/actions/runs/48709192853). See [execution evidence](execution-evidence.md) and [contributor review](contribution-review.md). See the current [authorship checkpoint](contribution-review.md). This is not a claim of full branch coverage or full validation of the expanded snapshot loader.
