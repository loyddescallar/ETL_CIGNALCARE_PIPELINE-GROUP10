import unittest
from pipeline.analytics_report import summarize


class AnalyticsReportTests(unittest.TestCase):

    def test_aggregation(self):
        result = summarize([
            ("Model A", "resolved", 2, 4, 8),
            ("Model A", "started", 1, 0, 4),
            ("Model B", "resolved", 1, 4, 4)
        ], 4)

        self.assertEqual(result["records"], 4)
        self.assertEqual(result["canonical_models"], 2)
        self.assertEqual(
            result["records_by_outcome"]["resolved"], 3
        )
        self.assertEqual(
            result["step_completion_percent"], 50.0
        )

    def test_zero_denominator(self):
        result = summarize([
            ("Model A", "started", 1, 0, 0)
        ], 1)

        self.assertIsNone(result["step_completion_percent"])

    def test_reconciliation_failure(self):
        with self.assertRaises(ValueError):
            summarize([
                ("Model A", "resolved", 1, 1, 1)
            ], 2)


if __name__ == "__main__":
    unittest.main()
