# Author: Loyd Kristian G. Descallar
# Date: 2026-12-11
# Test Suite: Extraction
# Description: Mocked retrieval, completeness, consistency and empty-source checks.
# Assigned reviewers: Loyd
# Attribution reviewed: 2026-12-11 (project-lead attestation)
# AI assistance: original test draft generated with AI; human code authorship is recorded only if confirmed.

import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from pipeline.extraction import controlled_extraction as C
from pipeline.extraction.extract_incremental import TABLES, serialize

STAMP = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
CONFIG = TABLES['users']


def record(identifier=1):
    return (identifier, ' Synthetic Location ', 'Active', STAMP, None, STAMP)


def source_cursor(records, count=None, null_count=0):
    cursor = MagicMock()
    cursor.fetchone.side_effect = [(null_count,), (len(records) if count is None else count,)]
    cursor.fetchall.return_value = records
    return cursor


class ExtractionSQATests(unittest.TestCase):
    def test_EX01_successful_data_retrieval(self):
        # Arrange: source-only retrieval; isolate validation.
        original = [record(1), record(2)]
        before = list(original)
        cursor = source_cursor(original)
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(C, 'validate_artifact', return_value='mock-sha') as validator:
                result, _ = C.extract_one(cursor, 'users', CONFIG, None, Path(tmp))
                validator.assert_called_once()
            with Path(result['input_file']).open(encoding='utf-8-sig', newline='') as f:
                actual = list(csv.reader(f))
            self.assertEqual(actual[0], CONFIG['columns'])
            self.assertEqual(actual[1:], [[serialize(x) for x in row[:-1]] for row in before])
            self.assertEqual(original, before)
            self.assertEqual(result['records'], 2)
            self.assertEqual(cursor.execute.call_count, 3)
            cursor.fetchall.assert_called_once_with()

    def test_EX02_data_completeness_validation(self):
        # The contract permits zero missing primary keys; nullable non-key values stay blank.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'users.csv'
            for rows in [[['1', ''], ['2', STAMP.isoformat()]], [['1', STAMP.isoformat()], ['', STAMP.isoformat()]]]:
                with self.subTest(missing_id=not rows[1][0]):
                    with path.open('w', encoding='utf-8', newline='') as f:
                        writer = csv.writer(f)
                        writer.writerow(['id', 'updated_at'])
                        writer.writerows(rows)
                    if rows[1][0]:
                        self.assertEqual(len(C.validate_artifact(path, ['id', 'updated_at'], rows)), 64)
                    else:
                        with self.assertRaisesRegex(ValueError, 'Missing primary key'):
                            C.validate_artifact(path, ['id', 'updated_at'], rows)
            cursor = source_cursor([], null_count=1)
            with self.assertRaisesRegex(ValueError, 'NULL watermark or primary key'):
                C.extract_one(cursor, 'users', CONFIG, None, Path(tmp))
            cursor.fetchall.assert_not_called()

    def test_EX03_data_consistency_validation(self):
        # An integer ID cannot contain a date. No value replacement is allowed.
        with tempfile.TemporaryDirectory() as tmp:
            cursor = source_cursor([record('2026-12-01')])
            with self.assertRaisesRegex(ValueError, 'Invalid integer primary key'):
                C.extract_one(cursor, 'users', CONFIG, None, Path(tmp))

    def test_EX04_successful_extraction_valid_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            cursor = source_cursor([record(1), record(2)])
            result, candidate = C.extract_one(cursor, 'users', CONFIG, None, Path(tmp))
            self.assertEqual(result['status'], 'VALIDATED')
            self.assertEqual(result['validation'], 'PASS')
            self.assertEqual(result['records'], 2)
            self.assertEqual(len(result['input_sha256']), 64)
            self.assertEqual(candidate, {'watermark': STAMP.isoformat(), 'id': '2'})
            # Existing string-ID source contracts must not be treated as integer IDs.
            config = TABLES['support_incidents']
            row = ('incident-test', 'signal', 'Signal issue', 'Synthetic Location', 'candidate',
                   1, 1, STAMP, STAMP, None, None, None, STAMP, None, STAMP)
            self.assertEqual(len(row), len(config['columns']) + 1)
            result, _ = C.extract_one(source_cursor([row]), 'support_incidents', config, None, Path(tmp))
            self.assertEqual(result['status'], 'VALIDATED')

    def test_EX05_empty_source_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            # A source claiming one required record but returning none must fail.
            with self.assertRaisesRegex(ValueError, 'source count mismatch'):
                C.extract_one(source_cursor([], count=1), 'users', CONFIG, None, Path(tmp))
            # A genuinely empty source is NO_WORK; do not invent a minimum-row rule.
            result, candidate = C.extract_one(source_cursor([]), 'users', CONFIG, None, Path(tmp))
            self.assertEqual(result['status'], 'NO_WORK')
            self.assertEqual(result['records'], 0)
            self.assertIsNone(candidate)
            previous = {'watermark': STAMP.isoformat(), 'id': '2'}
            result, candidate = C.extract_one(source_cursor([]), 'users', CONFIG, previous, Path(tmp))
            self.assertEqual(result['mode'], 'incremental')
            self.assertEqual(result['status'], 'NO_WORK')
            self.assertEqual(candidate, previous)


if __name__ == '__main__':
    unittest.main()
