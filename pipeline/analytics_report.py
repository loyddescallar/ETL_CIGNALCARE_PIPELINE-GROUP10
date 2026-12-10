"""Read-only analytics from successfully loaded batches."""

import argparse
import csv
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict

ROOT = Path(__file__).resolve().parents[1]


def summarize(rows, expected_count):
    models = Counter()
    outcomes = Counter()
    completed = 0
    total_steps = 0

    for model, outcome, count, steps, total in rows:
        models[model] += count
        outcomes[outcome] += count
        completed += steps
        total_steps += total

    records = sum(models.values())

    if records != expected_count:
        raise ValueError("Analytics reconciliation failed")

    return {
        "records": records,
        "canonical_models": len(models),
        "records_by_model": dict(models),
        "records_by_outcome": dict(outcomes),
        "steps_completed": completed,
        "total_steps": total_steps,
        "step_completion_percent": (
            round(100 * completed / total_steps, 2)
            if total_steps else None
        )
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--batch",
        default="20261018T170820026121Z"
    )
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")

    dsn = os.environ["WAREHOUSE_DATABASE_URL"]
    info = conninfo_to_dict(dsn)

    if (
        info.get("host") != "127.0.0.1"
        or info.get("hostaddr", "127.0.0.1") != "127.0.0.1"
        or info.get("dbname") != "cignalcare_warehouse"
        or info.get("service")
    ):
        raise ValueError("Unexpected warehouse target")

    with psycopg.connect(dsn) as conn:

        conn.execute(
            "SET TRANSACTION ISOLATION LEVEL "
            "REPEATABLE READ READ ONLY"
        )

        audit = conn.execute("""
            SELECT records_inserted
            FROM warehouse.load_log
            WHERE batch_id = %s
              AND status = 'SUCCESS'
              AND post_load_result = 'PASS'
        """, (args.batch,)).fetchone()

        if audit is None:
            raise ValueError("No validated successful batch")

        rows = conn.execute("""
            SELECT standardized_model_name,
                   outcome,
                   COUNT(*),
                   SUM(steps_completed),
                   SUM(total_steps)
            FROM warehouse.troubleshoot_outcomes
            WHERE batch_id = %s
            GROUP BY standardized_model_name, outcome
            ORDER BY standardized_model_name, outcome
        """, (args.batch,)).fetchall()

        result = summarize(rows, audit[0])

    result["batch_id"] = args.batch
    result["generated_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    output = ROOT / "state/analytics"
    output.mkdir(parents=True, exist_ok=True)

    (output / "summary.json").write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    for filename, values in [
        ("model_distribution.csv", result["records_by_model"]),
        ("outcome_distribution.csv", result["records_by_outcome"])
    ]:
        with (output / filename).open(
            "w", newline="", encoding="utf-8"
        ) as f:
            writer = csv.writer(f)
            writer.writerow(["category", "records"])
            writer.writerows(sorted(values.items()))

    print(json.dumps(result, indent=2))
    print("PASS: Analytics reconciliation")
    print("PASS: JSON and CSV reports generated")
    print("PASS: Read-only warehouse transaction")


if __name__ == "__main__":
    main()
