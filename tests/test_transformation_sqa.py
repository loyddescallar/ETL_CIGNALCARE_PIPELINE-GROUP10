# Author: John Mark Angelo Jebulan
# Date: 2026-12-11
# Test Suite: Transformation
# Description: S-01 mapping, missing values, type conversion, standardization, invalid and duplicate data, acceptance boundaries.
# Assigned reviewers: Maricar and John Mark
# Attribution reviewed: 2026-12-11 (project-lead attestation)
# AI assistance: original test draft generated with AI; human code authorship is recorded only if confirmed.

import copy
import sys
import unittest
from decimal import DecimalException
from pathlib import Path

from pipeline.transformation import transform_s01 as S
from pipeline.transformation import transform_snapshot as T

# The existing S-01 gate uses a sibling-module import.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pipeline' / 'transformation'))
import run_approved_s01 as G

COLUMNS = S.REQUIRED_COLUMNS + S.TRANSFORMED_COLUMNS


def fixture(identifier='synthetic-1', model='Pace HD'):
    return dict(zip(S.REQUIRED_COLUMNS, [
        identifier, '1', 'Synthetic Location', 'legacy-1', model,
        'issue-1', 'Synthetic issue', 'resolved', '2026-12-01T00:00:00',
        'session-1', 'guide', '1', '0', '1', '2', 'step-1'
    ], strict=True))


def transform(rows):
    return S.transform_rows(rows, S.build_model_mapping(rows), 'SQA-SYNTHETIC')


class TransformationSQATests(unittest.TestCase):
    def test_TR01_successful_transformation(self):
        original = [fixture()]
        before = copy.deepcopy(original)
        output, rejected, modified = transform(original)
        self.assertEqual(output, [dict(before[0], standardized_model_name='Pace HD', canonical_model_id='model_pace_hd')])
        self.assertEqual(rejected, [])
        self.assertEqual(modified, 1)
        self.assertEqual(original, before)
        self.assertEqual(S.validate_transformation(original, output, rejected, COLUMNS), [])

    def test_TR02_missing_value_handling(self):
        for missing in (None, '', '  '):
            with self.subTest(missing=missing):
                valid = fixture('good')
                valid['session_id'] = ''  # nullable value is preserved
                original = [valid, fixture('bad', missing)]
                output, rejected, modified = transform(original)
                self.assertEqual(len(output), 1)
                self.assertEqual(output[0]['session_id'], '')
                self.assertEqual(modified, 1)
                self.assertEqual(len(rejected), 1)
                self.assertEqual(rejected[0]['id'], 'bad')
                self.assertEqual(rejected[0]['rejection_rule'], S.RULE_ID)
                self.assertIn('blank', rejected[0]['rejection_reason'])
                self.assertEqual(rejected[0]['transformation_run_id'], 'SQA-SYNTHETIC')
                self.assertEqual(S.validate_transformation(original, output, rejected, COLUMNS), [])

    def test_TR03_data_type_conversion(self):
        self.assertEqual(T.amount('100.25'), 10025)
        self.assertIsInstance(T.amount('100.25'), int)
        self.assertEqual(T.money(10025), '100.25')
        self.assertEqual(T.timestamp('2026-12-01T08:00:00+08:00'), '2026-12-01T00:00:00.000000')
        self.assertEqual(T.timestamp('2026-12-01T09:00:00'), '2026-12-01T09:00:00.000000')

    def test_TR04_data_standardization(self):
        original = [fixture(model=' Ｐａｃｅ   HD ')]
        output, rejected, _ = transform(original)
        self.assertEqual(output[0]['model_name'], ' Ｐａｃｅ   HD ')
        self.assertEqual(output[0]['standardized_model_name'], 'Pace HD')
        self.assertEqual(output[0]['canonical_model_id'], 'model_pace_hd')
        self.assertEqual(rejected, [])
        self.assertEqual(T.norm('  Under   Review  '), 'under review')

    def test_TR05_invalid_data_handling(self):
        for bad in ('abc', '-1', '1.001', 'NaN'):
            with self.subTest(amount=bad):
                with self.assertRaises((ValueError, DecimalException)):
                    T.amount(bad)
        original = [fixture(model='!!!')]
        output, rejected, modified = transform(original)
        self.assertEqual(output, [])
        self.assertEqual(modified, 0)
        self.assertEqual(len(rejected), 1)
        self.assertIn('cannot produce a canonical identifier', rejected[0]['rejection_reason'])
        self.assertEqual(G.decide(1, 0, 1, True), 'REJECTED')

    def test_TR06_duplicate_record_handling(self):
        # S-01 rejects the entire batch, not silently deduplicating input.
        original = [fixture(), fixture()]
        output, rejected, _ = transform(original)
        errors = S.validate_transformation(original, output, rejected, COLUMNS)
        self.assertTrue(any('Duplicate output IDs detected' in error for error in errors))
        decision = G.decide(len(original), len(output), len(rejected), not errors)
        self.assertEqual(decision, 'REJECTED')
        # Therefore there is no approved output eligible for loading.
        self.assertNotEqual(decision, 'APPROVED')

    def test_TR_boundary_rejection_threshold(self):
        for total, out, rejected, expected in (
            (200, 199, 1, 'APPROVED'),  # 0.5%
            (100, 99, 1, 'APPROVED'),   # 1.0%
            (99, 98, 1, 'MANUAL_REVIEW'),  # >1.0%
        ):
            with self.subTest(total=total):
                self.assertEqual(G.decide(total, out, rejected, True), expected)
        self.assertEqual(G.decide(100, 99, 1, False), 'REJECTED')
        self.assertEqual(G.decide(100, 98, 1, True), 'REJECTED')


if __name__ == '__main__':
    unittest.main()
