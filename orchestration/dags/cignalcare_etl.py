"""Airflow 3.x DAGs; Windows ETL processes are invoked through WSL interop."""
import os
import re
import subprocess
from pathlib import Path
from datetime import timedelta
import pendulum
from airflow.sdk import dag, task

ROOT = Path(os.environ.get('CIGNALCARE_PROJECT_ROOT', str(Path(__file__).resolve().parents[2])))


def stage(name, value):
    exe = ROOT / '.venv/Scripts/python.exe'
    if not exe.is_file():
        raise RuntimeError('Windows ETL virtualenv not found')
    result = subprocess.run([str(exe), '-m', 'pipeline.run_analytics_stage', name, value],
                            cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                            errors='replace', env={**os.environ, 'PYTHONIOENCODING':'utf-8'},
                            timeout=900)
    if result.returncode != 0:
        # Avoid forwarding source data, connection diagnostics or credentials.
        code = next((x for x in result.stdout.splitlines() if x.startswith('STAGE_FAILED=')), 'STAGE_FAILED=ProcessError')
        raise RuntimeError(name + ': ' + code)
    markers = [x.split('=',1)[1] for x in result.stdout.splitlines() if x.startswith('STAGE_RESULT=')]
    if len(markers) != 1 or not re.fullmatch(r'[A-Za-z0-9_-]+', markers[0]):
        raise RuntimeError('Missing or invalid stage result')
    print(name + ' PASS: ' + markers[0])
    return markers[0]


def make_dag(dag_id, schedule, mode):
    @dag(dag_id=dag_id, schedule=schedule, start_date=pendulum.datetime(2026,12,10,tz='Asia/Manila'),
         catchup=False, max_active_runs=1, is_paused_upon_creation=True,
         default_args={'retries':0,'execution_timeout':timedelta(minutes=20)}, tags=['cignalcare','batch'])
    def flow():
        @task(task_id='extract_validate', pool='cignalcare_etl')
        def extract():
            return stage('extract', mode)
        @task(task_id='transform_approve', pool='cignalcare_etl')
        def transform(batch):
            return stage('transform', batch)
        @task(task_id='load_reconcile', pool='cignalcare_etl')
        def load(handover):
            return stage('load', handover)
        @task(task_id='verify_analytics', pool='cignalcare_etl')
        def verify(handover):
            return stage('verify', handover)
        verify(load(transform(extract())))
    return flow()

# Do not run the two DAGs concurrently: they share the same current snapshot.
historical_dag = make_dag('cignalcare_historical_demo', None, 'historical')
daily_dag = make_dag('cignalcare_daily_etl', '0 0 * * *', 'live')
