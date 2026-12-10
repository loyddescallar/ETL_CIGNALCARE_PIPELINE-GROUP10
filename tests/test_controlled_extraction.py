import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from pipeline.extraction import controlled_extraction as C


class ControlledExtractionTests(unittest.TestCase):
    def test_valid_artifact(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            path.write_text("id,name\n1,Test\n")
            self.assertEqual(len(C.validate_artifact(path, ["id", "name"], [["1", "Test"]])), 64)

    def test_duplicate_primary_key(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            path.write_text("id\n1\n1\n")
            with self.assertRaises(ValueError):
                C.validate_artifact(path, ["id"], [["1"], ["1"]])

    def test_count_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            path.write_text("id\n1\n")
            with self.assertRaises(ValueError):
                C.validate_artifact(path, ["id"], [])

    @patch.object(C, "extract_one")
    def test_failed_batch_preserves_checkpoint(self, extract):
        extract.side_effect = [({"records": 1}, {"watermark": "new", "id": "1"}), ValueError("Simulated failure")]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            checkpoint = root / "checkpoint.json"
            original = {"watermarks": {}, "approved_batches": []}
            checkpoint.write_text(json.dumps(original))
            with self.assertRaises(ValueError):
                C.run(MagicMock(), root)
            self.assertEqual(json.loads(checkpoint.read_text()), original)
            self.assertEqual(len(list(root.glob("*/failure.json"))), 1)

    @patch.object(C, "extract_one")
    def test_complete_batch_commits_checkpoint(self, extract):
        extract.return_value = ({"records": 0}, {"watermark": "2026-12-10T00:00:00", "id": "1"})
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            batch = C.run(MagicMock(), root)
            state = json.loads((root / "checkpoint.json").read_text())
            self.assertEqual(len(state["watermarks"]), 8)
            self.assertIn(batch, state["approved_batches"])
            self.assertEqual(extract.call_count, 8)


if __name__ == "__main__":
    unittest.main()
