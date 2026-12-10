# Analytics snapshot integration (Lab 2–5)

## Stage boundaries

The historical eight-table input is verified against the earlier Lab 3 approval and local readiness manifest. This is historical evidence, not a fresh live-source check. Stage 2 retains S-01 and creates four dimensions, two activity facts and a daily summary. Python maps and validates fields; SQL in an isolated SQLite memory database performs daily aggregation. Stage 3 consumes only approved transformed CSVs, verifies hashes, counts and headers, stages typed rows and performs a transactional full refresh in the dedicated local PostgreSQL `analytics` schema. The existing `warehouse` schema is preserved. Source data and runtime output remain ignored under local state.

## Business rules and design reconciliation

- Subscriber and plan keys use stable source integer identifiers, with uniqueness and foreign-key checks. Facts use composite source type and source record ID keys rather than generated surrogate keys. Issue keys are namespaced text values to avoid unsupported cross-category joins. Null subscriber or plan references are retained only where the source contract permits them; unresolved non-null references stop the batch. Incident references remain informational, not inferred foreign keys. S-01 canonical receiver fields and session ID are retained.
- Status labels use Unicode normalization, case folding and collapsed whitespace. Source issue labels are retained, and conflicting labels for a normalized issue key require review. Free-text technician descriptions and account identifiers are excluded from analytics. Location fallback uses the subscriber location when available.
- Only completed prepaid transactions contribute to transaction amount and transaction count. Load requests remain separate activity; paid and completed requests are counted independently. Shared references are not double-counted. A fulfilled request is defined by completed request status for this baseline, not a verified timestamp-based fulfillment rule. Monetary amounts are converted exactly to integer centavos during transformation; nonfinite, negative or excessive precision values stop the batch.
- Ticket pending means not resolved, and technician escalation counts technician-request records only. Self-service sessions are distinct session IDs per date; missing IDs use the individual source record. Resolved self-service sessions have at least one resolved record that day. Incident records are separate support activity. Top issue and location use daily support record frequencies and deterministic lexical tie breaking.
- Aware source timestamps are normalized to UTC; naive timestamps retain their recorded wall-clock time. The reporting day is provisional until the source timezone convention is confirmed. SQL summary outputs are computed during transformation, not load. Historical input includes demo-seeded records; the results are demonstration analytics, not independently verified business performance.

## Loading and operations

Source: `state/analytics_handover/<run>/handover.json` and seven CSV artifacts. Target: `cignalcare_warehouse.analytics`. Run IDs, source IDs, source hashes, table counts and artifact hashes are recorded by transformation. Full snapshot replacement is intentionally separate from the existing insert-only S-01 warehouse loader. Daily full snapshot refresh is the proposed analytics strategy; incremental extraction remains available separately but delta-only manifests are rejected by this loader workflow. Scheduling and live-source verification are not yet complete.

Order: four dimensions, transaction and support facts, daily aggregate. The database owner provisions the new dedicated schema under the local ETL role; this role can read/write only the designated analytics objects and retains its prior warehouse privileges. Tables and fields are defined in `pipeline/loading/analytics_schema.sql`. Source keys and fact composite keys enforce uniqueness; nullable dimension links are explicit. Foreign keys enforce dimensions before facts. No SCD history: the snapshot reflects the current validated input. Changes, late arrivals and deletions are represented only by a subsequent full approved snapshot.

Pre-load: local target guard, artifact integrity, exact headers, counts, local free storage, target column order, typed staging and transaction lock. Server disk capacity is an operator check (initial capacity checked during provisioning). The target's actual constraints reject invalid keys or values. Post-load: bidirectional `EXCEPT ALL` checks each typed staged row against target, including summaries and monetary values; audit and current-snapshot pointer commit atomically with data. An identical handover rerun is reconciled and skipped; conflicting previously loaded run IDs are rejected. Failed transactions roll back. The entire snapshot is rejected on critical failure, not partially published.

Local attempt logs record IDs, counts, status, timestamps and hash. Successful database audit rows retain each snapshot run ID and counts. Retain authorized local artifacts and logs for at least 12 months, longer when under audit. The operator investigates failures and informs the ETL lead manually, with at most two corrected retries and a 60-second wait for transient errors; no automatic retries. Back up the local target before major changes. No raw data is added to Git. Existing tracked historical data still requires authorization/privacy review.

## Commands

    python -m pipeline.transformation.transform_snapshot --source historical
    python -m pipeline.loading.load_snapshot --handover PATH --execute

The first command generates the handover; the second uses it without re-extraction or new transformation. Runtime results are not established by this specification. See local execution evidence after running the installer.
