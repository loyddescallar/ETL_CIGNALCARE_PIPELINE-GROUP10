"""Load only verified S-01 handover packages."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from pipeline.loading import load_s01 as L
from pipeline.loading.target_preflight import verify_target


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_handover(metadata_path):
    metadata_path = Path(metadata_path).resolve()
    folder = metadata_path.parent
    meta = json.loads(metadata_path.read_text(encoding="utf-8"))

    require(meta["decision"] == "APPROVED",
            "Handover is not approved")
    require(meta["ready_for_load"] is True,
            "Handover is not ready")
    require(meta["validation_status"] == "PASS",
            "Transformation validation failed")
    require(meta["table_name"] == "troubleshoot_outcomes",
            "Unexpected source table")
    require(meta["code_version"] == "S-01-v1.0.1",
            "Unsupported transformation version")

    require(bool(meta["run_id"]), "Missing transformation ID")
    require(bool(meta["parent_run_id"]), "Missing parent batch")
    require(bool(meta["approval_basis"]), "Missing approval basis")
    require(bool(meta["validation_reference"]),
            "Missing validation reference")

    read = meta["records_read"]
    output = meta["records_output"]
    rejected = meta["records_rejected"]

    require(all(type(n) is int for n in (read, output, rejected)),
            "Invalid record counts")
    require(read > 0 and output > 0 and rejected >= 0,
            "Invalid reconciliation counts")
    require(read == output + rejected,
            "Transformation reconciliation failed")
    require(meta["threshold_percent"] == 1,
            "Invalid rejection threshold")
    require(rejected * 100 <= read,
            "Rejection threshold exceeded")

    require(meta["output_file"] == "transformed.csv",
            "Unexpected artifact name")
    require(meta["log_file"] == "transformation_log.csv",
            "Unexpected log name")

    artifact = (folder / meta["output_file"]).resolve()
    log = (folder / meta["log_file"]).resolve()

    require(artifact.parent == folder and log.parent == folder,
            "Artifact outside handover directory")

    with log.open(encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))

    require(len(records) == 1, "Invalid transformation log")
    entry = records[0]

    for key in (
        "run_id", "parent_run_id", "table_name",
        "code_version", "input_sha256", "output_sha256"
    ):
        require(entry[key] == meta[key],
                f"Metadata mismatch: {key}")

    require(entry["batch_id"] == meta["parent_run_id"],
            "Batch lineage mismatch")
    require(entry["status"] == "SUCCESS",
            "Transformation execution failed")
    require(entry["validation_status"] == "PASS",
            "Transformation log validation failed")

    for key in (
        "records_read", "records_output", "records_rejected"
    ):
        require(int(entry[key]) == meta[key],
                f"Count mismatch: {key}")

    if meta["parent_run_id"] == L.BATCH:
        require(meta["output_sha256"] == L.DIGEST,
                "Historical output hash mismatch")

    rows = L.validate(
        artifact.read_bytes(),
        meta["output_sha256"],
        output
    )

    dates = [row[L.COLS.index("created_at")] for row in rows]

    require(all(d.tzinfo is None for d in dates),
            "Target timestamp contract mismatch")

    window = f"{entry['batch_window_start']} to {entry['batch_window_end']}"

    require(entry["batch_window_start"] and entry["batch_window_end"],
            "Missing batch window")

    distribution = Counter(
        row[L.COLS.index("standardized_model_name")]
        for row in rows
    )

    if meta["parent_run_id"] == L.BATCH:
        require(distribution == L.EXPECTED,
                "Historical distribution mismatch")

    return {
        "input_file": artifact,
        "batch_id": meta["parent_run_id"],
        "transformation_run_id": meta["run_id"],
        "digest": meta["output_sha256"],
        "expected_models": distribution,
        "expected_count": output,
        "batch_window": window
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--handover", required=True, type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    try:
        package = verify_handover(args.handover)

        print("PASS: Approved handover verified")
        print("Batch:", package["batch_id"])
        print("Transformation:", package["transformation_run_id"])
        print("Records:", package["expected_count"])
        print("SHA-256:", package["digest"])

        if not args.execute:
            print("VERIFY ONLY: No database connection or write")
            return 0

        return L._run_load(
            **package,
            target_database="cignalcare_warehouse",
            demo=False,
            preflight=verify_target
        )

    except Exception as error:
        print("REJECTED:", error)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
