"""Stage 3: load approved snapshot, no extraction or transformation."""
import csv
import json
import os
import shutil
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
from dotenv import load_dotenv
from pipeline.run_batch import verify_local_target
from pipeline.transformation.transform_snapshot import COLS, VERSION, sha, require

ROOT=Path(__file__).resolve().parents[2]

def validate_handover(path):
    path=Path(path).resolve(); base=(ROOT/'state/analytics_handover').resolve()
    require(path.parent.parent==base and path.name=='handover.json','Unexpected handover directory')
    m=json.loads(path.read_text(encoding='utf-8'))
    require(m['decision']=='APPROVED' and m['version']==VERSION and m['run_id']==path.parent.name,'Unapproved or incompatible snapshot')
    require(set(m['tables'])==set(COLS),'Incomplete transformed snapshot')
    for table,columns in COLS.items():
        artifact=path.parent/(table+'.csv'); item=m['tables'][table]
        require(artifact.resolve().parent==path.parent and sha(artifact)==item['sha256'],f'{table}: hash mismatch')
        with artifact.open(encoding='utf-8',newline='') as f:
            r=csv.reader(f); require(next(r,None)==columns,f'{table}: schema mismatch'); rows=list(r)
        require(len(rows)==item['count'] and all(len(x)==len(columns) for x in rows),f'{table}: count or width mismatch')
    return m

def load(path, *, demo_url=None):
    # Explicit opt-in for the separate synthetic SQA database. Default guard is unchanged.
    if demo_url is None:
        verify_local_target()
        target_url=os.environ['WAREHOUSE_DATABASE_URL']
        expected_db='cignalcare_warehouse'
    else:
        import re
        from psycopg.conninfo import conninfo_to_dict
        info=conninfo_to_dict(demo_url)
        expected_db=info.get('dbname','')
        match=re.fullmatch(r'cignalcare_sqa_demo_([0-9a-f]{8})',expected_db)
        require(match is not None and info.get('host')=='127.0.0.1' and info.get('hostaddr')=='127.0.0.1' and not info.get('service') and info.get('user')=='cignalcare_sqa_'+match.group(1),'Unsafe SQA demo database')
        target_url=demo_url
    path=Path(path).resolve(); m=validate_handover(path); digest=sha(path)
    logs=ROOT/'state/analytics_load'; logs.mkdir(parents=True,exist_ok=True); require(shutil.disk_usage(logs).free>=10*1024*1024,'Insufficient local log capacity')
    attempt='AN-LOAD-'+uuid4().hex; report={'run_id':attempt,'transformation_run_id':m['run_id'],'batch_id':m['batch_id'],'started_at':datetime.now(timezone.utc).isoformat(),'status':'FAILED','records_received':sum(x['count'] for x in m['tables'].values()),'records_inserted':0,'records_rejected':0,'version':'AN-LOAD-v1.0.0','sha256':digest}
    try:
        with psycopg.connect(target_url,connect_timeout=10) as conn:
            require(conn.execute('SELECT current_database()').fetchone()[0]==expected_db,'Unsafe database')
            conn.execute("SET LOCAL statement_timeout='60s'")
            conn.execute('LOCK TABLE analytics.current_snapshot IN EXCLUSIVE MODE')
            current=conn.execute('SELECT c.run_id,a.handover_sha256 FROM analytics.current_snapshot c JOIN analytics.snapshot_audit a USING(run_id)').fetchone()
            # Stage and verify every table before changing committed target rows.
            for table,columns in COLS.items():
                actual=conn.execute('SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s ORDER BY ordinal_position',('analytics',table)).fetchall()
                require([x[0] for x in actual]==columns,f'{table}: target schema mismatch')
                target=sql.Identifier('analytics',table); stage=sql.Identifier('stage_'+table)
                conn.execute(sql.SQL('CREATE TEMP TABLE {} (LIKE {}) ON COMMIT DROP').format(stage,target))
                artifact=path.parent/(table+'.csv')
                require(sha(artifact)==m['tables'][table]['sha256'],f'{table}: changed artifact')
                with conn.cursor() as cur, cur.copy(sql.SQL('COPY {} FROM STDIN WITH (FORMAT CSV, HEADER TRUE)').format(stage)) as copy:
                    copy.write(artifact.read_bytes())
                require(conn.execute(sql.SQL('SELECT COUNT(*) FROM {}').format(stage)).fetchone()[0]==m['tables'][table]['count'],f'{table}: staging count mismatch')
            skipped=current==(m['run_id'],digest)
            if not skipped:
                require(not conn.execute('SELECT 1 FROM analytics.snapshot_audit WHERE run_id=%s',(m['run_id'],)).fetchone(),'Older or conflicting handover already loaded')
                for table in reversed(COLS): conn.execute(sql.SQL('DELETE FROM {}').format(sql.Identifier('analytics',table)))
                for table in COLS: conn.execute(sql.SQL('INSERT INTO {} SELECT * FROM {}').format(sql.Identifier('analytics',table),sql.Identifier('stage_'+table)))
            for table in COLS:
                target=sql.Identifier('analytics',table); stage=sql.Identifier('stage_'+table)
                q=sql.SQL('SELECT EXISTS ((SELECT * FROM {} EXCEPT ALL SELECT * FROM {}) UNION ALL (SELECT * FROM {} EXCEPT ALL SELECT * FROM {}))').format(target,stage,stage,target)
                require(not conn.execute(q).fetchone()[0],f'{table}: post-load row reconciliation failed')
            if not skipped:
                conn.execute('INSERT INTO analytics.snapshot_audit(run_id,batch_id,handover_sha256,counts) VALUES (%s,%s,%s,%s)',(m['run_id'],m['batch_id'],digest,Jsonb({k:v['count'] for k,v in m['tables'].items()})))
                conn.execute('INSERT INTO analytics.current_snapshot VALUES (true,%s) ON CONFLICT(singleton) DO UPDATE SET run_id=excluded.run_id',(m['run_id'],))
        report.update(status='SKIPPED_ALREADY_LOADED' if skipped else 'SUCCESS',records_inserted=0 if skipped else report['records_received'],records_already_loaded=report['records_received'] if skipped else 0,pre_load_result='PASS',post_load_result='PASS')
    except Exception as e:
        report.update(error_code=getattr(e,'sqlstate',None) or type(e).__name__,records_rejected=report['records_received'])
        raise
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat(); (logs/(attempt+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8'); print('ANALYTICS LOAD:',report['status'])
    return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--handover',required=True,type=Path); p.add_argument('--execute',action='store_true'); a=p.parse_args(); validate_handover(a.handover); print('PASS: Handover verified');
    if a.execute: load(a.handover)
