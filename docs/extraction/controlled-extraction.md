# Controlled Batch Extraction

The controlled extractor reads the eight approved source tables using a read-only,
repeatable-read PostgreSQL snapshot. Source counts, exact serialized CSV values,
column contracts and primary-key integrity are validated before approval.
Watermarks advance atomically only after every table passes. Previous checkpoints
remain unchanged on failure. Only manifests listed in checkpoint.json are approved.

The checkpoint is independent of historical Lab 3 state; the first controlled
run establishes a new baseline. A stale execution.lock requires manual recovery
after confirming that no run is active. Backdated updates and deletions are not
guaranteed to be captured by timestamp watermarks.

Relationship validation, live database verification and downstream manifest
integration remain pending. Historical extraction artifacts are unchanged.

Verify without a source connection: `python -m pipeline.extraction.controlled_extraction`.
Do not run with --execute until the controlled integration test is ready.
