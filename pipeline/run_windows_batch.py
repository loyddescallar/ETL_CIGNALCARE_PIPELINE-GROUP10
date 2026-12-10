"""Run the four ETL stages sequentially and retain sanitized per-run evidence."""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
STAGES=('extract','transform','load','verify')


def invoke(stage,value):
    result=subprocess.run([sys.executable,'-m','pipeline.run_analytics_stage',stage,value],
        cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',
        env={**os.environ,'PYTHONIOENCODING':'utf-8'},timeout=900)
    if result.returncode:
        code=next((x for x in result.stdout.splitlines() if re.fullmatch(r'STAGE_FAILED=[A-Za-z0-9_]+',x)), 'STAGE_FAILED=ProcessError')
        raise RuntimeError(stage+': '+code)
    markers=[x.split('=',1)[1] for x in result.stdout.splitlines() if x.startswith('STAGE_RESULT=')]
    if len(markers)!=1 or not re.fullmatch(r'[A-Za-z0-9_-]+',markers[0]):
        raise RuntimeError('Invalid stage result')
    return markers[0]


def execute(mode,invoke_stage=invoke):
    value=mode
    results=[]
    for stage in STAGES:
        value=invoke_stage(stage,value)
        results.append({'stage':stage,'result':value,'status':'PASS'})
    return results


def historical_guard():
    # Never replace a newer live snapshot with demonstration records.
    import psycopg
    from pipeline.run_batch import verify_local_target
    from pipeline.transformation.transform_snapshot import HIST
    verify_local_target()
    with psycopg.connect(os.environ['WAREHOUSE_DATABASE_URL'],connect_timeout=10) as conn:
        conn.execute('SET TRANSACTION READ ONLY')
        current=conn.execute('SELECT a.batch_id FROM analytics.current_snapshot c JOIN analytics.snapshot_audit a USING(run_id)').fetchone()
        if current is None or current[0]!=HIST:
            raise RuntimeError('Historical demo requires current historical snapshot')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=['historical','live'],default='historical')
    a=p.parse_args()
    folder=ROOT/'state'/'windows_scheduled'
    folder.mkdir(parents=True,exist_ok=True)
    lock=folder/'execution.lock'
    run_id='WIN-ETL-'+uuid4().hex
    report={'run_id':run_id,'mode':a.mode,'started_at':datetime.now(timezone.utc).isoformat(),'status':'FAILED','stages':[]}
    locked=False
    try:
        lock.mkdir(); locked=True
        if a.mode=='historical': historical_guard()
        def recorded(stage,value):
            report['active_stage']=stage
            result=invoke(stage,value)
            report['stages'].append({'stage':stage,'result':result,'status':'PASS'})
            return result
        execute(a.mode,recorded)
        report['status']='SUCCESS'
    except Exception as exc:
        report['error_type']=type(exc).__name__
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat()
        path=folder/(run_id+'.json')
        tmp=path.with_suffix('.tmp')
        try:
            tmp.write_text(json.dumps(report,indent=2),encoding='utf-8'); tmp.replace(path)
        finally:
            if locked: lock.rmdir()
    print('SCHEDULED_ETL:',report['status'],run_id)
    return 0 if report['status']=='SUCCESS' else 1

if __name__=='__main__':
    raise SystemExit(main())
