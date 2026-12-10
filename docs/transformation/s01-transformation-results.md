# CignalCare+ Lab 4 — S-01 Transformation Results

## Historical Evidence Notice

This report documents S-01-v1.0.0.
The current output artifact was superseded by v1.0.1.
Its historical hash is retained for audit purposes.

For current evidence, refer to:

- `s01-v1.0.1-execution-results.md`
- `s01-v1.0.1-validation-report.md`

## Execution Summary

| Item | Result |
|---|---|
| Rule | `S-01` |
| Rule Version | `S-01-v1.0.0` |
| Run ID | `TRN-20261023T075321341949Z` |
| Parent Extraction Batch | `20261018T170820026121Z` |
| Input Table | `troubleshoot_outcomes` |
| Input Records | **138** |
| Output Records | **138** |
| Rejected Records | **0** |
| Issue-Affected Source Records | **137 (99.28%)** |
| Distinct Canonical Models | **6** |
| Validation | **PASS** |

## Input Artifact

- **Input file:** `data/extracted/20261018T170820768165Z_troubleshoot_outcomes.csv`
- **Input SHA-256:** `ad6dda69cd0f5904ca7fc964090005aadf7e5a19f7154f4b8274cf960fec0085`
- The input is a validated Lab 3 handover artifact and was not modified.

## Model Standardization Mapping

| Standardized Model Name | Canonical Model ID | Source Model IDs | Records |
|---|---|---|---:|
| Arion HD Cardless Zapper | `model_arion_hd_cardless_zapper` | model_1, model_2, model_4, model_6, model_8 | 30 |
| Changhong Silver HD | `model_changhong_silver_hd` | changhong-silver-hd, model_1, model_3, model_5, model_7 | 20 |
| GIEC HD | `model_giec_hd` | model_1, model_3, model_5, model_7 | 23 |
| Humax HD | `model_humax_hd` | model_1, model_3, model_5, model_7 | 21 |
| Pace HD | `model_pace_hd` | model_2, model_4, model_6, model_8 | 24 |
| Samsung HD | `model_samsung_hd` | model_2, model_4, model_6, model_8 | 20 |

## Output Artifact

- **Output file:** `data/transformed/S01_troubleshoot_outcomes_20261018T170820026121Z.csv`
- **Output SHA-256:** `f97776d421369b28c4af56859dda9ff9a714491b8d25e459bcc9d486ef66ea32`
- **Quarantine:** None

## Validation Results

- Record reconciliation: **PASS** — `138 = 138 + 0`
- Source values preserved: **PASS**
- Output ID uniqueness: **PASS**
- Model name → canonical ID: **PASS**
- Canonical ID → model name: **PASS**
- Deterministic canonicalization: **PASS**
- Generated file/header check: **PASS**

## Execution Metadata

- **Started:** `2026-10-23T07:53:21.341Z`
- **Finished:** `2026-10-23T07:53:21.390Z`
- **Duration:** `0.048 seconds`
- **Status:** `PASS`

## Acceptance

The S-01 run has a rejection rate of **0.00%** and a validation status of **PASS**.
