"""Process reviewer-approved batches from a local inbox."""

import argparse
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def process_queue(root, execute=False):
    root = Path(root)

    inbox = root / "inbox"
    processing = root / "processing"
    processed = root / "processed"
    held = root / "held"

    for folder in (inbox, processing, processed, held):
        folder.mkdir(parents=True, exist_ok=True)

    pending = sorted(inbox.glob("*.json"))

    if not pending:
        print("NO_WORK: No approved batches pending")
        return 0

    if not execute:
        print("Pending approved packages:", len(pending))
        return 0

    failed = 0

    for source in pending:
        name = uuid4().hex + "-" + source.name
        active = processing / name
        source.rename(active)

        command = [
            sys.executable,
            "-m", "pipeline.run_batch",
            "--approval-file", str(active.resolve()),
            "--execute"
        ]

        try:
            result = subprocess.run(command, cwd=ROOT)
            success = result.returncode == 0
        except Exception:
            success = False

        destination = processed if success else held
        active.rename(destination / name)

        if not success:
            failed += 1

    print("Packages processed:", len(pending))
    print("Packages held:", failed)

    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    return process_queue(
        ROOT / "state/scheduled",
        args.execute
    )


if __name__ == "__main__":
    raise SystemExit(main())
