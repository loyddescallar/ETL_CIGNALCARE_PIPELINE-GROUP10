# BAT 405 final audit issue templates

Create these as new follow-up issues, not historical claims. Keep issues open until their criteria are supported.

## [BAT405-FINAL] Stage 3 loading contract and schema traceability

Final-audit follow-up, not a retroactive development issue.

Acceptance criteria:
- [ ] Link approved handover, input lineage, target schema, load order, keys and full-refresh strategy.
- [ ] Disclose source-window and scheduling limitations.
- [ ] Link the final documentation commit/PR before closing.

Evidence: merged PR #41; `docs/loading/README.md`, `docs/analytics-snapshot.md`, `pipeline/loading/analytics_schema.sql`, `pipeline/loading/load_snapshot.py`, `docs/final-compliance-audit.md`.

## [BAT405-FINAL] Stage 3 validation, rollback and audit traceability

Final-audit follow-up, not a retroactive development issue.

Acceptance criteria:
- [ ] Link actual historical load/reconciliation and S-01 rollback evidence.
- [ ] Link verified snapshot rerun and synthetic blocked-load evidence (PR #43).
- [ ] Document per-table logging and expanded fault-injection limitations; do not claim unperformed tests.
- [ ] Link the final audit PR; close only after review.

Files: `docs/loading/local-integration-results.md`, `docs/final-compliance-audit.md`, `docs/sqa/execution-evidence.md`, `pipeline/loading/load_snapshot.py`.

## [BAT405-FINAL] Verify read-only business analytics dashboard

Final-audit follow-up, not a retroactive development issue.

Acceptance criteria:
- [ ] Generate dashboard from actual committed local warehouse data.
- [ ] Reconcile counts, completed transaction revenue and tickets.
- [ ] Verify date filtering, understandable metrics and business interpretation in browser.
- [ ] Keep actual generated data local; link implementation and verification PR before closing.

Rubric: BAT 405 repository requirement 11.

## [BAT405-FINAL] Review outstanding academic and privacy requirements

Final-audit follow-up, not a retroactive development issue.

Acceptance criteria:
- [ ] Confirm instructor acceptance of Windows scheduler fallback and full snapshot strategy.
- [ ] Review authorization for pre-existing tracked historical transformed CSV; avoid new disclosure.
- [ ] Verify actual individual ETL contributions and link evidence without inventing authorship.
- [ ] Record unresolved items transparently; close only after confirmed resolution.

Evidence: `docs/final-compliance-audit.md`, `docs/sqa/contribution-review.md`, original Lab 3/4 issues. No production writes or unnecessary source-data access.
