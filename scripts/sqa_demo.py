"""Actual eight-table synthetic ETL demonstration in a new local PostgreSQL database.
Never uses DATABASE_URL or the historical WAREHOUSE_DATABASE_URL for writes.
Unit tests are separate from this integration demonstration.
"""
import csv
import getpass
import json
import os
import secrets
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'pipeline/transformation'))
from pipeline.extraction import controlled_extraction as E
from pipeline.transformation import transform_snapshot as T
from pipeline.loading import load_snapshot as L

FIXTURES = ROOT / 'tests/fixtures/sqa_demo'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def fixture_data():
    a, b = '2026-12-01T10:00:00', '2026-12-02T11:00:00'
    return {
        'users': [dict(id=1, location='Synthetic Area A', status='active', created_at=a),
                  dict(id=2, location='Synthetic Area B', status='active', created_at=b)],
        'prepaid_plans': [dict(id=1, plan_code='TEST100', plan_name='Synthetic 100', amount='100.00', validity_days=30, status='active', created_at=a),
                          dict(id=2, plan_code='TEST150', plan_name='Synthetic 150', amount='150.00', validity_days=30, status='active', created_at=a)],
        'prepaid_transactions': [dict(id=1, reference_no='DEMO-001', user_id=1, plan_id=1, amount='100.00', payment_method='cash', transaction_date=a, status='completed', created_at=a),
                                 dict(id=2, reference_no='DEMO-002', user_id=2, plan_id=2, amount='150.00', payment_method='cash', transaction_date=b, status='completed', created_at=b)],
        'load_requests': [dict(id=1, user_id=1, plan_id=1, amount='100.00', payment_method='cash', payment_status='paid', reference_no='DEMO-001', payment_completed_at=a, fulfilled_at=a, status='Completed', created_at=a),
                          dict(id=2, user_id=2, plan_id=2, amount='150.00', payment_method='cash', payment_status='pending', reference_no='DEMO-003', status='Received', created_at=b)],
        'tickets': [dict(id=1,user_id=1,category='Connection Issue',priority='Normal',status='Resolved',created_at=a),
                    dict(id=2,user_id=2,category='Device Concern',priority='High',status='Submitted',created_at=b)],
        'technician_requests': [dict(id=1,user_id=1,issueDescription='Synthetic concern',source='demo_seed',screen_issue='No Signal',status='Completed',created_at=a),
                                dict(id=2,user_id=2,issueDescription='Synthetic concern',source='demo_seed',screen_issue='Black Screen',status='Scheduled',created_at=b)],
        'troubleshoot_outcomes': [dict(id='DEMO-T1',user_id=1,location='Synthetic Area A',model_id='old-pace',model_name='  Pace  HD ',issue_id='weak_signal',issue_label='Weak Signal',outcome='resolved',created_at=a,session_id='SESSION-A',support_mode='full',is_final=1,video_watched=0,steps_completed=3,total_steps=3),
                                  dict(id='DEMO-T2',user_id=2,location='Synthetic Area B',model_id='old-samsung',model_name='Samsung HD',issue_id='weak_signal',issue_label='Weak Signal',outcome='started',created_at=b,session_id='SESSION-B',support_mode='full',is_final=0,video_watched=0,steps_completed=0,total_steps=3)],
        'support_incidents': [dict(id='DEMO-I1',issue_key='weak_signal',issue_label='Weak Signal',location='Synthetic Area A',status='candidate',report_count=1,distinct_subscribers=1,first_reported_at=a,last_reported_at=a,created_at=a)]
    }


def write_fixtures():
    data = fixture_data()
    require(set(data)==set(E.E.TABLES),'Fixture table scope mismatch')
    for kind in ('success','failure'):
        directory=FIXTURES/kind
        directory.mkdir(parents=True,exist_ok=True)
        for table, rows in data.items():
            columns=E.E.TABLES[table]['columns']
            require(all(set(row)<=set(columns) for row in rows),f'Unknown fixture field: {table}')
            path=directory/(table+'.csv')
            require(not path.exists(),f'Fixture already exists: {path.name}')
            with path.open('w',encoding='utf-8',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n'); writer.writeheader()
                for row in rows:
                    record=dict(row)
                    if kind=='failure' and table=='troubleshoot_outcomes' and row['id']=='DEMO-T2':
                        record['model_name']=''
                    writer.writerow(record)
    print('PASS: Two synthetic eight-table CSV packages created')


def coltype(col, config):
    if col=='id': return 'integer' if config['id_type']=='int' else 'text'
    if col in {'user_id','plan_id','validity_days','is_final','video_watched','steps_completed','total_steps','report_count','distinct_subscribers'}: return 'integer'
    if col=='amount': return 'numeric(14,2)'
    if col.endswith('_at') or col=='transaction_date': return 'timestamp'
    return 'text'


def seed(conn, kind, create=False):
    for table,config in E.E.TABLES.items():
        ident=sql.Identifier('public',table)
        if create:
            fields=[sql.SQL('{} {}').format(sql.Identifier(c),sql.SQL(coltype(c,config))) for c in config['columns']]
            conn.execute(sql.SQL('CREATE TABLE {} ({}, PRIMARY KEY (id))').format(ident,sql.SQL(', ').join(fields)))
        else:
            conn.execute(sql.SQL('DELETE FROM {}').format(ident))
        path=FIXTURES/kind/(table+'.csv')
        with conn.cursor() as cur, cur.copy(sql.SQL('COPY {} FROM STDIN WITH (FORMAT CSV, HEADER TRUE)').format(ident)) as copy:
            copy.write(path.read_bytes())


def snapshot(conn):
    counts={table:conn.execute(sql.SQL('SELECT COUNT(*) FROM {}').format(sql.Identifier('analytics',table))).fetchone()[0] for table in T.COLS}
    revenue=conn.execute('SELECT COALESCE(SUM(total_transaction_amount),0) FROM analytics.daily_analytics_summary').fetchone()[0]
    audit=conn.execute('SELECT COUNT(*) FROM analytics.snapshot_audit').fetchone()[0]
    run=conn.execute('SELECT run_id FROM analytics.current_snapshot').fetchone()
    return {'counts':counts,'revenue':str(revenue),'audit_count':audit,'current_run':run[0] if run else None}


def main():
    suffix=uuid4().hex[:8]
    db='cignalcare_sqa_demo_'+suffix
    role='cignalcare_sqa_'+suffix
    secret=secrets.token_urlsafe(32)
    # Only take the local port from the already configured warehouse; never reuse its DSN for writes.
    config=dotenv_values(ROOT/'.env')
    existing=conninfo_to_dict(config['WAREHOUSE_DATABASE_URL'])
    require(existing.get('host')=='127.0.0.1' and existing.get('hostaddr','127.0.0.1')=='127.0.0.1' and existing.get('dbname')=='cignalcare_warehouse' and not existing.get('service'),'Unexpected existing warehouse configuration')
    port=int(existing.get('port',5432))
    password=getpass.getpass('Local PostgreSQL postgres password (not displayed): ')
    admin=dict(host='127.0.0.1',hostaddr='127.0.0.1',port=port,user='postgres',password=password,connect_timeout=10)
    base=ROOT/'state/sqa_demo'/('DEMO-'+suffix)
    base.mkdir(parents=True,exist_ok=False)
    report={'database':db,'mode':'synthetic integration demonstration','status':'FAILED','started_at':datetime.now(timezone.utc).isoformat()}
    try:
        with psycopg.connect(**admin,dbname='postgres',autocommit=True) as conn:
            require(conn.execute('SELECT current_database()').fetchone()[0]=='postgres','Unexpected administrative connection')
            conn.execute(sql.SQL('CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD {}').format(sql.Identifier(role),sql.Literal(secret)))
            conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(db)))
            conn.execute(sql.SQL('REVOKE CONNECT ON DATABASE {} FROM PUBLIC').format(sql.Identifier(db)))
            conn.execute(sql.SQL('GRANT CONNECT, TEMPORARY ON DATABASE {} TO {}').format(sql.Identifier(db),sql.Identifier(role)))
        with psycopg.connect(**admin,dbname=db) as conn:
            require(conn.execute('SELECT current_database()').fetchone()[0]==db,'Unsafe demo provision target')
            seed(conn,'success',create=True)
            conn.execute(sql.SQL('GRANT USAGE ON SCHEMA public TO {}').format(sql.Identifier(role)))
            conn.execute(sql.SQL('GRANT SELECT ON ALL TABLES IN SCHEMA public TO {}').format(sql.Identifier(role)))
            conn.execute(sql.SQL('CREATE SCHEMA analytics AUTHORIZATION {}').format(sql.Identifier(role)))
            conn.execute(sql.SQL('SET LOCAL ROLE {}').format(sql.Identifier(role)))
            conn.execute((ROOT/'pipeline/loading/analytics_schema.sql').read_text(encoding='utf-8'))
        url=make_conninfo(host='127.0.0.1',hostaddr='127.0.0.1',port=port,dbname=db,user=role,password=secret)
        connect=lambda: psycopg.connect(url,connect_timeout=10)
        print('PASS: Dedicated synthetic database provisioned:',db,flush=True)
        # Override only artifact roots; actual extraction, transformation and SQL loader execute.
        with patch.object(T,'ROOT',base), patch.object(L,'ROOT',base):
            def extract():
                return E.run(connect,root=base/'state/controlled_extraction',full_snapshot=True)
            first=extract()
            approved=T.transform(first)
            meta=L.validate_handover(approved)
            success=L.load(approved,demo_url=url)
            require(success['status']=='SUCCESS','Expected first load success')
            repeat=L.load(approved,demo_url=url)
            require(repeat['status']=='SKIPPED_ALREADY_LOADED','Expected idempotent rerun')
            with connect() as conn:
                conn.execute('SET TRANSACTION READ ONLY')
                before=snapshot(conn)
            expected={'dim_date':2,'dim_subscriber':2,'dim_plan':2,'dim_issue':5,'fact_transaction_activity':4,'fact_support_activity':7,'daily_analytics_summary':2}
            require(before['counts']==expected,'Unexpected synthetic warehouse counts')
            require(Decimal(before['revenue'])==Decimal('250.00'),'Synthetic revenue mismatch')
            require(sum(meta['source_counts'].values())==15,'Synthetic source count mismatch')
            require(before['audit_count']==1,'Unexpected successful audit count')
            report['success']={'batch_id':first,'transformation_run_id':meta['run_id'],'load_status':success['status'],'rerun_status':repeat['status'],'warehouse':before,'transformed_directory':str(approved.parent.relative_to(ROOT))}
            print('SUCCESS DATASET: PASS; source=15; revenue=250.00; idempotent rerun PASS',flush=True)
            # Seed the second fixture into ONLY the new synthetic source database.
            with psycopg.connect(**admin,dbname=db) as conn:
                require(conn.execute('SELECT current_database()').fetchone()[0]==db,'Unsafe demo seed target')
                seed(conn,'failure')
            second=extract()
            previous=set((base/'state/analytics_handover').iterdir())
            try:
                T.transform(second)
            except ValueError as exc:
                require('S-01 requires review before snapshot' in str(exc),'Unexpected failure reason')
            else:
                raise RuntimeError('Failure dataset unexpectedly approved; load blocked by demo guard')
            new=set((base/'state/analytics_handover').iterdir())-previous
            require(len(new)==1,'Unexpected failed transformation folders')
            folder=new.pop()
            handovers=list((folder/'s01').glob('*/handover_metadata.json'))
            require(len(handovers)==1,'Missing S-01 rejection evidence')
            rejected=json.loads(handovers[0].read_text(encoding='utf-8'))
            require(rejected['decision']=='MANUAL_REVIEW' and rejected['records_read']==2 and rejected['records_rejected']==1 and not rejected['ready_for_load'],'Unexpected S-01 rejection accounting')
            require(not (folder/'handover.json').exists(),'Unapproved analytics handover exists')
            with connect() as conn:
                conn.execute('SET TRANSACTION READ ONLY')
                after=snapshot(conn)
            require(before==after,'Warehouse changed after rejected dataset')
            report['failure']={'batch_id':second,'pipeline_status':'FAILED_EXPECTED','decision':rejected['decision'],'records_rejected':1,'rejection_rate_percent':50,'downstream_load_invoked':False,'quarantine':str((handovers[0].parent/'quarantine.csv').relative_to(ROOT)),'warehouse_unchanged':True,'warehouse':after}
            print('FAILURE DATASET: EXPECTED REJECTION; 1/2 quarantined; downstream load blocked; warehouse unchanged',flush=True)
        report['status']='SUCCESS'
        print(json.dumps(report,indent=2))
        print('PASS: Both demonstrations verified. Database retained:',db)
    except Exception as exc:
        report['error_type']=type(exc).__name__
        # Only report known diagnostic messages, never DSNs/passwords.
        print('STOP:',type(exc).__name__,str(exc) if isinstance(exc,RuntimeError) else '')
        return 1
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat()
        (base/'receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('Evidence:',base/'receipt.json')
    return 0

if __name__=='__main__':
    if '--prepare' in sys.argv: write_fixtures()
    else: raise SystemExit(main())
