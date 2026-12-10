import json
import tempfile
import unittest
import csv
import hashlib
from pathlib import Path

from pipeline.loading import load_approved_s01 as A
from pipeline.loading import load_s01 as L


class HandoverCompatibilityTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

        artifact = self.folder / "transformed.csv"

        row = [
            "test-1", "1", "Test", "m", "Model",
            "i", "Issue", "resolved", "2026-01-01T00:00:00",
            "s", "full", "1", "0", "1", "1", "",
            "Model", "model_x"
        ]

        with artifact.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(L.COLS)
            writer.writerow(row)

        self.meta = {
            "decision": "APPROVED",
            "ready_for_load": True,
            "validation_status": "PASS",
            "table_name": "troubleshoot_outcomes",
            "code_version": "S-01-v1.0.1",
            "run_id": "TEST-TRN",
            "parent_run_id": "TEST-BATCH",
            "records_read": 1,
            "records_output": 1,
            "records_rejected": 0,
            "threshold_percent": 1,
            "input_sha256": "a" * 64,
            "output_sha256": hashlib.sha256(
                artifact.read_bytes()
            ).hexdigest(),
            "approval_basis": "Synthetic fixture",
            "validation_reference": "Synthetic test",
            "output_file": "transformed.csv",
            "log_file": "transformation_log.csv"
        }

        self.entry = {
            **self.meta,
            "status": "SUCCESS",
            "batch_id": "TEST-BATCH",
            "batch_window_start": "2026-01-01T00:00:00",
            "batch_window_end": "2026-01-01T00:00:00"
        }

        with (self.folder / "transformation_log.csv").open(
            "w", newline="", encoding="utf-8"
        ) as f:
            writer = csv.DictWriter(f, fieldnames=self.entry.keys())
            writer.writeheader()
            writer.writerow(self.entry)

    def verify(self):
        path = self.folder / "handover_metadata.json"
        path.write_text(json.dumps(self.meta), encoding="utf-8")
        return A.verify_handover(path)

    def test_approved(self):
        self.assertEqual(self.verify()["expected_count"], 1)

    def test_manual_review(self):
        self.meta["decision"] = "MANUAL_REVIEW"
        with self.assertRaises(ValueError):
            self.verify()

    def test_not_ready(self):
        self.meta["ready_for_load"] = False
        with self.assertRaises(ValueError):
            self.verify()

    def test_hash_mismatch(self):
        (self.folder / "transformed.csv").write_text("tampered")
        with self.assertRaises(ValueError):
            self.verify()

    def test_lineage_mismatch(self):
        self.meta["parent_run_id"] = "WRONG"
        with self.assertRaises(ValueError):
            self.verify()

    def test_count_mismatch(self):
        self.meta["records_output"] = 2
        with self.assertRaises(ValueError):
            self.verify()

    def test_threshold_exceeded(self):
        self.meta["records_read"] = 2
        self.meta["records_rejected"] = 1
        with self.assertRaises(ValueError):
            self.verify()

    def test_path_escape(self):
        self.meta["output_file"] = "../transformed.csv"
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == "__main__":
    unittest.main()
