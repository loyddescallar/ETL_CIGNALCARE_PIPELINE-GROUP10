"""Controlled batch coordination for approved S-01 inputs."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict

ROOT = Path(__file__).resolve().parents[1]


def verify_local_target():
    load_dotenv(ROOT / ".env")

    info = conninfo_to_dict(
        os.environ["WAREHOUSE_DATABASE_URL"]
    )

    if (
        info.get("host") != "127.0.0.1"
        or info.get("hostaddr", "127.0.0.1") != "127.0.0.1"
        or info.get("dbname") != "cignalcare_warehouse"
        or info.get("service")
    ):
        raise ValueError("Only the dedicated local warehouse is allowed")


def run_stage(command):
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True
    )

    print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")

    if result.returncode != 0:
        raise RuntimeError(
            f"Stage stopped with exit code {result.returncode}"
        )

    return result.stdout


def run_batch(historical=False, approval_file=None,
              handover=None, execute=False):

    if sum((historical, approval_file is not None,
            handover is not None)) != 1:
        raise ValueError("Select exactly one approved input")

    if execute:
        verify_local_target()

    if handover is None:
        command = [
            sys.executable,
            str(ROOT / "pipeline/transformation/run_approved_s01.py")
        ]

        if historical:
            command.append("--historical")
        else:
            command.extend([
                "--approval-file",
                str(Path(approval_file).resolve())
            ])

        output = run_stage(command)

        paths = [
            line.split("Handover metadata:", 1)[1].strip()
            for line in output.splitlines()
            if line.startswith("Handover metadata:")
        ]

        if len(paths) != 1:
            raise RuntimeError("Missing or ambiguous handover")

        handover = Path(paths[0])

    handover = Path(handover).resolve()

    if not handover.is_file():
        raise ValueError("Handover file missing")

    command = [
        sys.executable, "-m",
        "pipeline.loading.load_approved_s01",
        "--handover", str(handover)
    ]

    if execute:
        command.append("--execute")

    run_stage(command)

    print("PASS: Controlled batch completed")


def main():
    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--historical", action="store_true")
    group.add_argument("--approval-file", type=Path)
    group.add_argument("--handover", type=Path)

    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    try:
        run_batch(
            args.historical,
            args.approval_file,
            args.handover,
            args.execute
        )
        return 0
    except Exception as error:
        print("BATCH STOPPED:", error)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
