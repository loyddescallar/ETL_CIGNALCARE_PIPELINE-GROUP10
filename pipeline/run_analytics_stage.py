"""Windows-side stage entry point for Airflow; no credentials in output."""
import argparse
import json
import os
from pathlib import Path
import psycopg
from dotenv import load_dotenv
from pipeline.extraction import controlled_extraction as E
from pipeline.transformation import transform_snapshot as T
from pipeline.loading import load_snapshot as L
from pipeline.run_batch import verify_local_target

ROOT = Path(__file__).resolve().parents[1]

def run(stage, value):
    if stage == 'extract':
        if value == 'historical':
            T.historical()  # verify the previously approved local artifacts
            return 'historical'
        if value != 'live':
            raise ValueError('Unknown extraction mode')
        load_dotenv(ROOT / '.env')
        if os.getenv('CIGNALCARE_ALLOW_LIVE_READ') != '1':
            raise ValueError('Live extraction is disabled by the operator')
        return E.run(lambda: psycopg.connect(os.environ['DATABASE_URL'],
                     connect_timeout=15, sslmode=os.getenv('DB_SSLMODE', 'require')),
                     full_snapshot=True)
    if stage == 'transform':
        return T.transform(value).parent.name
    if stage == 'load':
        base = (ROOT / 'state/analytics_handover').resolve()
        path = (base / value / 'handover.json').resolve()
        if path.parent.parent != base or path.parent.name != value:
            raise ValueError('Invalid handover ID')
        result = L.load(path)
        if result['status'] not in ('SUCCESS', 'SKIPPED_ALREADY_LOADED'):
            raise ValueError('Load failed')
        return value
    if stage == 'verify':
        verify_local_target()
        with psycopg.connect(os.environ['WAREHOUSE_DATABASE_URL'], connect_timeout=10) as conn:
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            row = conn.execute('SELECT run_id FROM analytics.current_snapshot').fetchone()
            if row != (value,):
                raise ValueError('Unexpected current snapshot')
            metrics = conn.execute("""SELECT
                (SELECT COUNT(*) FROM analytics.fact_transaction_activity),
                (SELECT COUNT(*) FROM analytics.fact_support_activity),
                (SELECT COALESCE(SUM(amount),0) FROM analytics.fact_transaction_activity
                    WHERE source_type='prepaid_transactions' AND is_completed),
                (SELECT COALESCE(SUM(total_transaction_amount),0) FROM analytics.daily_analytics_summary),
                (SELECT COUNT(*) FROM warehouse.troubleshoot_outcomes)""").fetchone()
            if metrics[2] != metrics[3] or metrics[4] != 138:
                raise ValueError('Warehouse reconciliation failed')
            print('PASS: Current snapshot, revenue and historical warehouse reconciled')
        return value
    raise ValueError('Unknown stage')

def main():
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=['extract','transform','load','verify'])
    p.add_argument('value')
    a = p.parse_args()
    try:
        print('STAGE_RESULT=' + str(run(a.stage,a.value)))
    except Exception as exc:
        print('STAGE_FAILED=' + type(exc).__name__)
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
