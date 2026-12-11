# SQA contributor review and authorship

The project lead approved the closest equal allocation (5–5–5–4) of the 19 required cases. Assignment does not establish authorship. New extraction and transformation files are AI-assisted drafts; the existing loading header is retained as historical attribution and still needs confirmation. The professor requires the actual author, date, suite and description in every submitted unit-test file.

| Assigned reviewer | Required cases | Count | Actual contribution / commit | Confirmation |
|---|---|---:|---|---|
| Loyd | EX-01–EX-05 | 5 | Pending actual record | Pending |
| Maricar | TR-01–TR-05 | 5 | Pending actual record | Pending |
| John Paul | LD-01–LD-05 | 5 | Pending actual record | Pending |
| John Mark | TR-06, LD-06–LD-08 | 4 | Pending actual record | Pending |

## Required review procedure

1. Each member opens their assigned methods in `tests/test_extraction_sqa.py`, `tests/test_transformation_sqa.py` or `tests/test_loading_sqa.py` and independently explains the inputs, expected behavior and assertions.
2. Each member performs a genuine code contribution or review; record the specific change or review, actual date and corresponding commit/PR where applicable. A review alone is not code authorship.
3. Record actual authors (and AI assistance where applicable) in the submitted test headers. Where several contributors wrote a file, list their actual contributions or split by contributor if needed. Retain prior genuine attribution and use the actual writing/revision date, not a fabricated date.
4. Run `python scripts/run_sqa_tests.py`; investigate any failure, and do not change a valid expectation just to make it pass.
5. Verify final contributor records and remote CI before the manual PR merge. If a member cannot confirm contribution or authorship, disclose that gap rather than mark it complete.

Existing supplemental regression tests are retained; if submitted as part of the unit-test deliverable, they also require genuine author header review. The 19-case allocation excludes the three supplemental dedicated methods.
