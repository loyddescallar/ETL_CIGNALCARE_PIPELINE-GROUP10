import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pipeline import run_scheduled as S


class ScheduledTests(unittest.TestCase):

    def test_empty_queue(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(
                S.process_queue(folder, True), 0
            )

    @patch.object(S.subprocess, "run")
    def test_successful_batch(self, run):
        run.return_value = SimpleNamespace(returncode=0)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "inbox").mkdir()
            (root / "inbox/batch.json").write_text("{}")

            self.assertEqual(S.process_queue(root, True), 0)
            self.assertEqual(
                len(list((root / "processed").glob("*.json"))),
                1
            )
            run.assert_called_once()

    @patch.object(S.subprocess, "run")
    def test_failed_batch_held(self, run):
        run.return_value = SimpleNamespace(returncode=1)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "inbox").mkdir()
            (root / "inbox/batch.json").write_text("{}")

            self.assertEqual(S.process_queue(root, True), 1)
            self.assertEqual(
                len(list((root / "held").glob("*.json"))),
                1
            )


if __name__ == "__main__":
    unittest.main()
