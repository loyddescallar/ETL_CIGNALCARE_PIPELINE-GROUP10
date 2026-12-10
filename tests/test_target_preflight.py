import unittest

from pipeline.loading.target_preflight import (
    expected_columns, validate_columns
)


class TargetPreflightTests(unittest.TestCase):

    def test_valid_schema(self):
        validate_columns(expected_columns())

    def test_missing_column(self):
        actual = expected_columns()
        actual["troubleshoot_outcomes"].pop()
        with self.assertRaises(ValueError):
            validate_columns(actual)

    def test_wrong_type(self):
        actual = expected_columns()
        actual["troubleshoot_outcomes"][0] = (
            "id", "integer", "NO"
        )
        with self.assertRaises(ValueError):
            validate_columns(actual)

    def test_audit_schema_mismatch(self):
        actual = expected_columns()
        actual["load_log"].pop()
        with self.assertRaises(ValueError):
            validate_columns(actual)


if __name__ == "__main__":
    unittest.main()
