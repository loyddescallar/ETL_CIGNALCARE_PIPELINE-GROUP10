"""Controlled Lab 3 to Lab 4 acceptance and handover."""

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

import transform_s01 as T

ROOT = T.BASE_DIR
THRESHOLD = 1
HISTORICAL_BATCH = "20261018T170820026121Z"
HISTORICAL_HASH = (
    "ad6dda69cd0f5904ca7fc964090005aad"
    "f7e5a19f7154f4b8274cf960fec0085"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def historical_approval():
    source = T.DEFAULT_INPUT_FILE.resolve()
    report = ROOT / "docs/extraction/extraction-validation-results.md"

    require(
        "| Overall validation | **PASS** |"
        in report.read_text(encoding="utf-8"),
        "Historical validation did not pass"
    )

    with (ROOT / "state/extraction_log.csv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        matches = [
            row for row in csv.DictReader(f)
            if row["batch_id"] == HISTORICAL_BATCH
            and row["table_name"] == "troubleshoot_outcomes"
            and row["mode"] == "full_initial"
            and row["status"] == "SUCCESS"
        ]

    require(len(matches) == 1, "Historical lineage mismatch")

    row = matches[0]

    require(
        (ROOT / row["output_file"]).resolve() == source,
        "Extraction artifact path mismatch"
    )
    require(int(row["extracted_rows"]) == 138, "Count mismatch")

    return {
        "decision": "APPROVED",
        "batch_id": HISTORICAL_BATCH,
        "table_name": "troubleshoot_outcomes",
        "input_file": str(source),
        "input_sha256": HISTORICAL_HASH,
        "records": 138,
        "approval_basis": "Previously validated historical baseline",
        "validation_reference": str(report.relative_to(ROOT))
    }


def verify_approval(approval):
    require(approval["decision"] == "APPROVED",
            "Extraction is not approved")
    require(approval["table_name"] == "troubleshoot_outcomes",
            "Unexpected source table")
    require(bool(approval["batch_id"]), "Missing batch ID")
    require(bool(approval["approval_basis"]), "Missing approval basis")
    require(bool(approval["validation_reference"]),
            "Missing validation evidence")

    source = (ROOT / approval["input_file"]).resolve()

    require(source.is_file(), "Input is missing")
    require(T.sha256_file(source) == approval["input_sha256"],
            "Input hash mismatch")

    columns, rows = T.read_csv(source)

    require(columns == T.REQUIRED_COLUMNS, "Schema mismatch")
    require(len(rows) == approval["records"], "Record count mismatch")
    require(len(rows) > 0, "Empty extraction requires review")

    ids = [row.get("id", "") for row in rows]

    require(all(value.strip() for value in ids), "Missing identifier")
    require(len(ids) == len(set(ids)), "Duplicate identifier")

    return source


def decide(records, output, rejected, validation_passed):
    if (
        not validation_passed
        or records <= 0
        or output <= 0
        or min(output, rejected) < 0
        or records != output + rejected
    ):
        return "REJECTED"

    if rejected * 100 > records * THRESHOLD:
        return "MANUAL_REVIEW"

    return "APPROVED"


def run(approval, destination=None):
    source = verify_approval(approval)

    run_id = T.generate_run_id()
    destination = destination or ROOT / "state/handover"
    folder = destination / run_id
    folder.mkdir(parents=True, exist_ok=False)

    output = folder / "transformed.csv"
    quarantine = folder / "quarantine.csv"
    log = folder / "transformation_log.csv"
    report = folder / "report.md"

    command = [
        sys.executable, str(Path(T.__file__).resolve()),
        "--input-file", str(source),
        "--parent-run-id", approval["batch_id"],
        "--run-id", run_id,
        "--output-file", str(output),
        "--quarantine-file", str(quarantine),
        "--log-file", str(log),
        "--report-file", str(report)
    ]

    execution = subprocess.run(command)

    metadata = {
        "run_id": run_id,
        "parent_run_id": approval["batch_id"],
        "table_name": approval["table_name"],
        "code_version": T.RULE_VERSION,
        "decision": "REJECTED",
        "ready_for_load": False,
        "input_sha256": approval["input_sha256"],
        "threshold_percent": THRESHOLD,
        "approval_basis": approval["approval_basis"],
        "validation_reference": approval["validation_reference"]
    }

    try:
        with log.open(encoding="utf-8-sig", newline="") as f:
            records = list(csv.DictReader(f))

        require(len(records) == 1, "Unexpected log count")
        row = records[0]

        require(row["run_id"] == run_id, "Run ID mismatch")
        require(row["parent_run_id"] == approval["batch_id"],
                "Parent batch mismatch")
        require(row["input_sha256"] == approval["input_sha256"],
                "Input lineage mismatch")
        require(T.sha256_file(source) == approval["input_sha256"],
                "Input changed during execution")

        read = int(row["records_read"])
        written = int(row["records_output"])
        rejected = int(row["records_rejected"])

        require(read == approval["records"], "Input count mismatch")
        require(output.is_file(), "Missing output")
        require(T.sha256_file(output) == row["output_sha256"],
                "Output integrity mismatch")
        require(len(T.read_csv(output)[1]) == written,
                "Output count mismatch")

        if rejected:
            require(quarantine.is_file(), "Missing quarantine")
            require(len(T.read_csv(quarantine)[1]) == rejected,
                    "Quarantine count mismatch")

        decision = decide(
            read, written, rejected,
            execution.returncode == 0
            and row["validation_status"] == "PASS"
            and row["status"] == "SUCCESS"
        )

        metadata.update({
            "decision": decision,
            "ready_for_load": decision == "APPROVED",
            "records_read": read,
            "records_output": written,
            "records_rejected": rejected,
            "rejection_rate_percent": 100 * rejected / read if read else None,
            "output_file": output.name,
            "output_sha256": row["output_sha256"],
            "validation_status": row["validation_status"],
            "log_file": log.name,
            "report_file": report.name,
            "quarantine_file": quarantine.name if rejected else None
        })

    except Exception as error:
        metadata["error"] = str(error)

    temporary = folder / "handover.tmp"
    final = folder / "handover_metadata.json"

    temporary.write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    temporary.replace(final)

    print("\nAcceptance decision:", metadata["decision"])
    print("Ready for Load:", metadata["ready_for_load"])
    print("Handover metadata:", final)

    return metadata


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--historical", action="store_true")
    group.add_argument("--approval-file", type=Path)
    args = parser.parse_args()

    try:
        approval = (
            historical_approval() if args.historical
            else json.loads(args.approval_file.read_text(encoding="utf-8"))
        )
        result = run(approval)

        return {
            "APPROVED": 0,
            "MANUAL_REVIEW": 2,
            "REJECTED": 1
        }[result["decision"]]

    except Exception as error:
        print("REJECTED:", error)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
