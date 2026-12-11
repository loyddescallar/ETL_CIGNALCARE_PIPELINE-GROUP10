"""Single-command SQA runner; block unmocked PostgreSQL connections."""
import argparse
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--all', action='store_true', help='Include retained regression suite')
    args = parser.parse_args()
    pattern = 'test_*.py' if args.all else 'test_*_sqa.py'
    with patch('psycopg.connect', side_effect=AssertionError('Unmocked PostgreSQL connection blocked')):
        suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern=pattern)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    expected = 76 if args.all else 22
    if result.testsRun != expected or (not args.all and result.skipped):
        print(f'Unexpected suite size or skipped mandatory tests: {result.testsRun}/{expected}')
        return 1
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
