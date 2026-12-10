import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline import run_batch as R


class BatchRunnerTests(unittest.TestCase):

    @patch.object(R, "run_stage")
    def test_failed_transformation_blocks_loading(self, stage):
        stage.side_effect = RuntimeError("Rejected")
        with self.assertRaises(RuntimeError):
            R.run_batch(historical=True)
        self.assertEqual(stage.call_count, 1)

    @patch.object(R, "run_stage")
    def test_missing_handover_blocks_loading(self, stage):
        stage.return_value = "No metadata"
        with self.assertRaises(RuntimeError):
            R.run_batch(historical=True)
        self.assertEqual(stage.call_count, 1)

    @patch.object(R, "run_stage")
    def test_successful_sequence(self, stage):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "handover_metadata.json"
            path.write_text("{}")
            stage.side_effect = [
                f"Handover metadata: {path}",
                "PASS"
            ]
            R.run_batch(historical=True)
            self.assertEqual(stage.call_count, 2)

    @patch.object(R, "run_stage")
    def test_existing_handover_verify_only(self, stage):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "handover_metadata.json"
            path.write_text("{}")
            R.run_batch(handover=path)
            command = stage.call_args.args[0]
            self.assertNotIn("--execute", command)

    @patch.object(R, "run_stage")
    @patch.object(R, "verify_local_target")
    def test_execution_guard(self, guard, stage):
        guard.side_effect = ValueError("Unsafe target")
        with self.assertRaises(ValueError):
            R.run_batch(historical=True, execute=True)
        stage.assert_not_called()


if __name__ == "__main__":
    unittest.main()
