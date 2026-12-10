import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(
    Path(__file__).resolve().parents[1] / "pipeline/transformation"
))

import run_approved_s01 as G


HISTORICAL_AVAILABLE = (
    G.T.DEFAULT_INPUT_FILE.is_file()
    and (G.ROOT / "state/extraction_log.csv").is_file()
)


class AcceptanceTests(unittest.TestCase):

    def synthetic_approval(self, folder):
        source = Path(folder) / "synthetic.csv"
        rows = []

        for i in range(3):
            row = dict.fromkeys(G.T.REQUIRED_COLUMNS, "")
            row["id"] = str(i + 1)
            row["model_name"] = "Test Receiver"
            rows.append(row)

        G.T.write_csv(source, G.T.REQUIRED_COLUMNS, rows)

        return {
            "decision": "APPROVED",
            "batch_id": "SYNTHETIC-TEST",
            "table_name": "troubleshoot_outcomes",
            "input_file": str(source),
            "input_sha256": G.T.sha256_file(source),
            "records": 3,
            "approval_basis": "Synthetic fixture",
            "validation_reference": "Portable regression test"
        }

    def test_synthetic_approved_handover(self):
        with tempfile.TemporaryDirectory() as folder:
            approval = self.synthetic_approval(folder)
            result = G.run(approval, Path(folder))
            self.assertEqual(result["decision"], "APPROVED")
            self.assertEqual(result["records_output"], 3)
            self.assertTrue(result["ready_for_load"])


    def test_clean_batch(self):
        self.assertEqual(G.decide(138, 138, 0, True), "APPROVED")

    def test_threshold_boundary(self):
        self.assertEqual(G.decide(100, 99, 1, True), "APPROVED")

    def test_excessive_rejections(self):
        self.assertEqual(G.decide(100, 98, 2, True), "MANUAL_REVIEW")

    def test_failed_validation(self):
        self.assertEqual(G.decide(100, 100, 0, False), "REJECTED")

    def test_reconciliation_failure(self):
        self.assertEqual(G.decide(100, 98, 1, True), "REJECTED")

    def test_empty_batch(self):
        self.assertEqual(G.decide(0, 0, 0, True), "REJECTED")

    def test_all_rejected(self):
        self.assertEqual(G.decide(100, 0, 100, True), "REJECTED")

    def test_unapproved_extraction(self):
        with self.assertRaises(ValueError):
            G.verify_approval({"decision": "MANUAL_REVIEW"})

    @unittest.skipUnless(HISTORICAL_AVAILABLE,
                         "Authorized historical files unavailable")
    def test_historical_approval(self):
        approval = G.historical_approval()
        self.assertTrue(G.verify_approval(approval).is_file())

    def test_tampered_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            approval = self.synthetic_approval(folder)
            approval["input_sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                G.verify_approval(approval)

    def test_incorrect_record_count(self):
        with tempfile.TemporaryDirectory() as folder:
            approval = self.synthetic_approval(folder)
            approval["records"] = 2
            with self.assertRaises(ValueError):
                G.verify_approval(approval)

    @unittest.skipUnless(HISTORICAL_AVAILABLE,
                         "Authorized historical files unavailable")
    def test_approved_handover(self):
        with tempfile.TemporaryDirectory() as folder:
            result = G.run(G.historical_approval(), Path(folder))
            self.assertEqual(result["decision"], "APPROVED")
            self.assertTrue(result["ready_for_load"])
            self.assertEqual(result["records_output"], 138)
            self.assertEqual(
                result["output_sha256"],
                "c18aac712d58f892628ccae7e36e97e22710951a456cd6694a68c3f445e9461c"
            )

    def test_manual_review_handover(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            source = tmp / "synthetic.csv"
            rows = []

            for i in range(10):
                row = dict.fromkeys(G.T.REQUIRED_COLUMNS, "")
                row["id"] = str(i + 1)
                row["model_name"] = "Test Receiver" if i else ""
                rows.append(row)

            G.T.write_csv(source, G.T.REQUIRED_COLUMNS, rows)

            approval = {
                "decision": "APPROVED",
                "batch_id": "SYNTHETIC-TEST",
                "table_name": "troubleshoot_outcomes",
                "input_file": str(source),
                "input_sha256": G.T.sha256_file(source),
                "records": 10,
                "approval_basis": "Synthetic regression fixture only",
                "validation_reference": "Local synthetic test"
            }

            result = G.run(approval, tmp)
            self.assertEqual(result["decision"], "MANUAL_REVIEW")
            self.assertFalse(result["ready_for_load"])
            self.assertEqual(result["records_rejected"], 1)


if __name__ == "__main__":
    unittest.main()
