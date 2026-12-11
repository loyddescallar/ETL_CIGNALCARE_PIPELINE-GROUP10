"""Read-only extraction with atomic batch-level checkpoints."""
import argparse
import csv
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql
from dotenv import load_dotenv
from pipeline.extraction import extract_incremental as E

ROOT = E.BASE_DIR
STATE = ROOT / "state/controlled_extraction"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def atomic_json(path, value):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as f:
        json.dump(value, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    temporary.replace(path)


def validate_artifact(path, columns, expected, id_type=None):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        require(next(reader, None) == columns, "CSV schema mismatch")
        rows = list(reader)
    require(len(rows) == len(expected), "CSV count mismatch")
    require(rows == expected, "CSV value reconciliation failed")
    require(all(len(row) == len(columns) for row in rows), "CSV width mismatch")
    ids = [row[0] for row in rows]
    require(all(x.strip() for x in ids), "Missing primary key")
    require(len(ids) == len(set(ids)), "Duplicate primary key")
    # Source contract: integer IDs must remain integer identifiers.
    if id_type == "int":
        require(all(re.fullmatch(r"[+-]?[0-9]+", x) for x in ids),
                "Invalid integer primary key")
        require(len(ids) == len(set(map(int, ids))), "Duplicate primary key")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_one(cur, table, config, previous, folder):
    columns = config["columns"]
    source = sql.Identifier("public", table)
    wm = E.build_watermark_expression(config)
    key = sql.Identifier("id")
    cur.execute(sql.SQL(
        "SELECT COUNT(*) FROM {} WHERE {} IS NULL OR {} IS NULL"
    ).format(source, wm, key))
    require(cur.fetchone()[0] == 0, f"{table}: NULL watermark or primary key")
    predicate = sql.SQL("TRUE")
    parameters = ()
    if previous:
        predicate = sql.SQL("({}, {}) > (%s, %s)").format(wm, key)
        parameters = (datetime.fromisoformat(previous["watermark"]),
                      E.convert_state_id(previous["id"], config["id_type"]))
    cur.execute(sql.SQL("SELECT COUNT(*) FROM {} WHERE {}").format(source, predicate), parameters)
    count = cur.fetchone()[0]
    cur.execute(sql.SQL("SELECT {}, {} FROM {} WHERE {} ORDER BY {}, {}").format(
        sql.SQL(", ").join(sql.Identifier(c) for c in columns),
        wm, source, predicate, wm, key), parameters)
    raw = cur.fetchall()
    require(len(raw) == count, f"{table}: source count mismatch")
    rows = [[E.serialize(value) for value in row[:-1]] for row in raw]
    output = folder / f"{table}.csv"
    with output.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(rows)
    digest = validate_artifact(output, columns, rows, config["id_type"])
    candidate = previous
    if raw:
        candidate = {"watermark": E.iso(raw[-1][-1]), "id": E.serialize(raw[-1][0])}
    return {"table_name": table, "mode": "incremental" if previous else "full_initial",
            "records": count, "input_file": str(output.resolve()), "input_sha256": digest,
            "lower_watermark": previous, "upper_watermark": candidate,
            "validation": "PASS", "status": "VALIDATED" if count else "NO_WORK"}, candidate


def run(connect, root=STATE, full_snapshot=False):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    lock = root / "execution.lock"
    lock.mkdir()
    try:
        checkpoint = root / "checkpoint.json"
        old = (json.loads(checkpoint.read_text(encoding="utf-8")) if checkpoint.exists()
               else {"watermarks": {}, "approved_batches": []})
        watermarks = {} if full_snapshot else dict(old["watermarks"])
        batch_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:12]
        folder = root / batch_id
        folder.mkdir()
        tables = []
        try:
            with connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                    for table, config in E.TABLES.items():
                        result, candidate = extract_one(cur, table, config, watermarks.get(table), folder)
                        tables.append(result)
                        if candidate is not None:
                            watermarks[table] = candidate
            atomic_json(folder / "manifest.json", {"batch_id": batch_id, "status": "VALIDATED", "tables": tables})
            # Only checkpoint-listed manifests may be consumed downstream.
            atomic_json(checkpoint, {"watermarks": watermarks,
                                    "approved_batches": old["approved_batches"] + [batch_id]})
        except Exception as error:
            atomic_json(folder / "failure.json", {"batch_id": batch_id, "status": "REJECTED",
                                                  "error_type": type(error).__name__})
            raise
        print("APPROVED BATCH:", batch_id)
        print("Tables validated:", len(tables))
        print("Records:", sum(t["records"] for t in tables))
        return batch_id
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        print("VERIFY ONLY: No source database connection")
        return
    load_dotenv(ROOT / ".env")
    run(lambda: psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15,
                                sslmode=os.getenv("DB_SSLMODE", "require")))


if __name__ == "__main__":
    main()
