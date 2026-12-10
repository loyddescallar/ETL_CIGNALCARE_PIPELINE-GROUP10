"""Stage 2: build an approved dimensional snapshot from validated extraction."""
import csv
import hashlib
import json
import re
import sqlite3
from contextlib import closing
import sys
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4
from pipeline.extraction.extract_incremental import TABLES

ROOT = Path(__file__).resolve().parents[2]
HIST = '20261018T170820026121Z'
VERSION = 'AN-TRN-v1.0.0'
COUNTS = {'users':107,'prepaid_plans':8,'prepaid_transactions':110,'load_requests':58,'tickets':37,'technician_requests':19,'troubleshoot_outcomes':138,'support_incidents':1}
COLS = {
    'dim_date': 'date_key full_date day_of_week month_number month_name quarter_number year_number',
    'dim_subscriber': 'subscriber_key source_user_id location account_status source_created_at analytics_loaded_at',
    'dim_plan': 'plan_key source_plan_id plan_code plan_name plan_amount validity_days plan_status',
    'dim_issue': 'issue_key normalized_issue_key issue_label issue_category analytics_loaded_at',
    'fact_transaction_activity': 'source_type source_record_id date_key subscriber_key plan_key amount payment_method payment_status activity_status activity_timestamp is_completed',
    'fact_support_activity': 'source_type source_record_id date_key subscriber_key issue_key location activity_status priority incident_id is_technician_escalation is_self_service is_resolved activity_timestamp session_id standardized_model_name canonical_model_id',
    'daily_analytics_summary': 'summary_date total_transactions total_transaction_amount total_load_requests paid_load_requests fulfilled_load_requests total_tickets resolved_tickets pending_tickets technician_escalations troubleshooting_sessions self_service_resolved incident_records top_issue top_location calculated_at updated_at'
}
COLS = {k:v.split() for k,v in COLS.items()}

def require(ok, message):
    if not ok: raise ValueError(message)

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def norm(s): return ' '.join(unicodedata.normalize('NFKC',s or '').strip().casefold().split())
def timestamp(s):
    d = datetime.fromisoformat(s)
    if d.tzinfo is not None: d=d.astimezone(timezone.utc).replace(tzinfo=None)
    return d.isoformat(timespec='microseconds')
def amount(s):
    d=Decimal(s); require(d.is_finite() and d>=0 and d==d.quantize(Decimal('0.01')), 'Invalid monetary value'); return int(d*100)
def money(cents): return format(Decimal(cents)/100,'.2f')
def opt(s): return s if s else None

def read_source(entry, table, base):
    p=(base/entry['path']).resolve()
    require(p.is_relative_to(base.resolve()), 'Source path escaped approved root')
    require(p.is_file() and sha(p)==entry['sha256'], f'{table}: artifact hash mismatch')
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f); require(r.fieldnames==TABLES[table]['columns'],f'{table}: schema mismatch'); rows=list(r)
    require(all(None not in x and all(v is not None for v in x.values()) for x in rows),f'{table}: invalid row width')
    require(len(rows)==entry['count'], f'{table}: count mismatch')
    ids=[r['id'] for r in rows]; require(all(i.strip() for i in ids) and len(set(ids))==len(ids), f'{table}: invalid keys')
    return p,rows

def historical():
    manifest=json.loads((ROOT/'state/batch_a_historical_readiness.json').read_text(encoding='utf-8'))
    require(manifest['batch_id']==HIST and manifest['status']=='HISTORICAL_LOCAL_CHECK_PASS','Historical readiness missing')
    require('| Overall validation | **PASS** |' in (ROOT/'docs/extraction/extraction-validation-results.md').read_text(encoding='utf-8'),'Historical validation not approved')
    require(set(manifest['tables'])==set(TABLES),'Incomplete input')
    data={}; paths={}
    for name,entry in manifest['tables'].items():
        require(entry['count']==COUNTS[name],f'{name}: historical count mismatch')
        paths[name],data[name]=read_source(entry,name,ROOT)
    return HIST,data,paths,manifest['tables']

def controlled_snapshot(batch_id):
    """Accept full snapshots only; deltas cannot replace a complete warehouse."""
    base=ROOT/'state/controlled_extraction'; folder=(base/batch_id).resolve()
    require(folder.parent==base.resolve(),'Invalid batch ID')
    checkpoint=json.loads((base/'checkpoint.json').read_text(encoding='utf-8'))
    require(batch_id in checkpoint['approved_batches'],'Extraction checkpoint not approved')
    m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    require(m['batch_id']==batch_id and m['status']=='VALIDATED','Invalid extraction manifest')
    require(len(m['tables'])==len(TABLES) and {x['table_name'] for x in m['tables']}==set(TABLES),'Incomplete batch')
    data={}; paths={}; entries={}
    for item in m['tables']:
        name=item['table_name']; require(item['mode']=='full_initial' and item['validation']=='PASS','Full validated snapshots required')
        p=Path(item['input_file']).resolve(); require(p.parent==folder,'Input path mismatch')
        entry={'path':str(p.relative_to(ROOT)),'count':item['records'],'sha256':item['input_sha256']}
        paths[name],data[name]=read_source(entry,name,ROOT); entries[name]=entry
    return batch_id,data,paths,entries

def build(data, now):
    """Apply transformation rules; aggregate via SQL in an isolated memory database."""
    out={k:[] for k in COLS}; users={int(r['id']):r for r in data['users']}; plans={int(r['id']):r for r in data['prepaid_plans']}
    require(len(users)==len(data['users']) and len(plans)==len(data['prepaid_plans']),'Duplicate numeric ID')
    for key,r in sorted(users.items()): out['dim_subscriber'].append((key,key,opt(r['location']),norm(r['status']),timestamp(r['created_at']),now))
    for key,r in sorted(plans.items()): out['dim_plan'].append((key,key,r['plan_code'],r['plan_name'],money(amount(r['amount'])),int(r['validity_days']),norm(r['status'])))
    dates={}; issues={}; tx=[]; support=[]
    def datekey(t):
        d=datetime.fromisoformat(t).date(); key=int(d.strftime('%Y%m%d'))
        dates[key]=(key,d.isoformat(),d.strftime('%A'),d.month,d.strftime('%B'),(d.month-1)//3+1,d.year); return key
    def link(r,k,parents,required=False):
        if not r.get(k):
            require(not required,f'Missing required {k}'); return None
        i=int(r[k]); require(i in parents,f'Unmatched {k}'); return i
    for table in ('prepaid_transactions','load_requests'):
        for r in data[table]:
            t=timestamp(r['transaction_date'] if table=='prepaid_transactions' else r['created_at']); status=norm(r['status']); paid=norm(r.get('payment_status','')) or None
            completed=status=='completed'; cents=amount(r['amount']); user=link(r,'user_id',users); plan=link(r,'plan_id',plans,table=='prepaid_transactions')
            tx.append((table,int(r['id']),datekey(t),user,plan,cents,opt(r['payment_method']),paid,status,t,completed))
    # Revenue is exclusively completed prepaid transactions; requests remain separate activity.
    for table in ('tickets','technician_requests','troubleshoot_outcomes','support_incidents'):
        for r in data[table]:
            t=timestamp(r['created_at']); user=link(r,'user_id',users,True) if table!='support_incidents' else None
            if table=='tickets': label=r['category']; issue='ticket:'+norm(label); status=norm(r['status'])
            elif table=='technician_requests': label=r.get('screen_issue') or 'Unclassified'; issue='technician:'+norm(label); status=norm(r['status'])
            else:
                label=r['issue_label']; issue='support:'+norm(r.get('issue_id') or r.get('issue_key')); status=norm(r.get('outcome') or r.get('status'))
            require(bool(norm(label)) and bool(issue.split(':',1)[1]),'Missing issue classification')
            if issue in issues: require(norm(issues[issue][2])==norm(label),'Conflicting issue labels')
            else: issues[issue]=(issue,issue,label,issue.split(':')[0],now)
            location=opt(r.get('location')) or (opt(users[user]['location']) if user is not None else None)
            escalated=table=='technician_requests'; self_service=table=='troubleshoot_outcomes'; resolved=(status in ('resolved','completed'))
            support.append((table,r['id'],datekey(t),user,issue,location,status,opt(r.get('priority')),opt(r.get('incident_id')) if table!='support_incidents' else r['id'],escalated,self_service,resolved,t,opt(r.get('session_id')),opt(r.get('standardized_model_name')),opt(r.get('canonical_model_id'))))
    out['dim_date']=[dates[k] for k in sorted(dates)]; out['dim_issue']=[issues[k] for k in sorted(issues)]
    out['fact_transaction_activity']=[(*r[:5],money(r[5]),*r[6:]) for r in tx]; out['fact_support_activity']=support
    # Use SQL to derive daily summaries from already transformed facts, before loading.
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE TABLE tx (kind, id, day, subscriber, plan, cents INTEGER, method, paid, status, ts, completed INTEGER)')
        db.execute('CREATE TABLE support (kind,id,day,subscriber,issue,location,status,priority,incident,escalated INTEGER,selfservice INTEGER,resolved INTEGER,ts,session,model,canonical)')
        db.executemany('INSERT INTO tx VALUES (?,?,?,?,?,?,?,?,?,?,?)',tx); db.executemany('INSERT INTO support VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',support)
        for k in sorted(dates):
            a=db.execute("""SELECT COUNT(*) FILTER(WHERE kind='prepaid_transactions' AND completed=1), COALESCE(SUM(cents) FILTER(WHERE kind='prepaid_transactions' AND completed=1),0), COUNT(*) FILTER(WHERE kind='load_requests'), COUNT(*) FILTER(WHERE kind='load_requests' AND paid='paid'), COUNT(*) FILTER(WHERE kind='load_requests' AND completed=1) FROM tx WHERE day=?""",(k,)).fetchone()
            b=db.execute("""SELECT COUNT(*) FILTER(WHERE kind='tickets'), COUNT(*) FILTER(WHERE kind='tickets' AND resolved=1), COUNT(*) FILTER(WHERE kind='tickets' AND resolved=0), COUNT(*) FILTER(WHERE kind='technician_requests'), COUNT(DISTINCT COALESCE('s:'||session,'r:'||id)) FILTER(WHERE kind='troubleshoot_outcomes'), COUNT(DISTINCT COALESCE('s:'||session,'r:'||id)) FILTER(WHERE kind='troubleshoot_outcomes' AND resolved=1), COUNT(*) FILTER(WHERE kind='support_incidents') FROM support WHERE day=?""",(k,)).fetchone()
            top_issue=db.execute('SELECT issue FROM support WHERE day=? GROUP BY issue ORDER BY COUNT(*) DESC,issue LIMIT 1',(k,)).fetchone()
            top_location=db.execute('SELECT location FROM support WHERE day=? AND location IS NOT NULL GROUP BY location ORDER BY COUNT(*) DESC,location LIMIT 1',(k,)).fetchone()
            out['daily_analytics_summary'].append((dates[k][1],a[0],money(a[1]),*a[2:],*b,issues[top_issue[0]][2] if top_issue else None,top_location[0] if top_location else None,now,now))
    require(len(tx)+len(support)+len(users)+len(plans)==sum(len(v) for v in data.values()),'Source coverage mismatch')
    require(sum(Decimal(r[2]) for r in out['daily_analytics_summary'])==sum(Decimal(money(r[5])) for r in tx if r[0]=='prepaid_transactions' and r[-1]),'Revenue reconciliation failure')
    return out

def transform(source='historical'):
    batch,data,paths,entries=historical() if source=='historical' else controlled_snapshot(source)
    run_id='AN-TRN-'+uuid4().hex
    folder=ROOT/'state/analytics_handover'/run_id; folder.mkdir(parents=True)
    # S-01 remains a separate approved upstream rule, not part of loading.
    sys.path.insert(0,str(ROOT/'pipeline/transformation'))
    import run_approved_s01 as G
    if data['troubleshoot_outcomes']:
        approval={'decision':'APPROVED','batch_id':batch,'table_name':'troubleshoot_outcomes','input_file':str(paths['troubleshoot_outcomes']),'input_sha256':entries['troubleshoot_outcomes']['sha256'],'records':len(data['troubleshoot_outcomes']),'approval_basis':'Validated historical readiness or controlled checkpoint','validation_reference':source}
        s01=G.run(approval,folder/'s01'); require(s01['decision']=='APPROVED' and s01['records_rejected']==0,'S-01 requires review before snapshot')
        s01_id=s01['run_id']
        s01_file=folder/'s01'/s01_id/'transformed.csv'
        require(sha(s01_file)==s01['output_sha256'],'S-01 output integrity mismatch')
        with s01_file.open(encoding='utf-8-sig',newline='') as f:
            transformed=list(csv.DictReader(f))
        require(len(transformed)==len(data['troubleshoot_outcomes']) and {r['id'] for r in transformed}=={r['id'] for r in data['troubleshoot_outcomes']},'S-01 coverage mismatch')
        data['troubleshoot_outcomes']=transformed
    else: s01_id=None
    # Fixed transformation timestamp from snapshot identity? use actual run timestamp; rerun is a new handover.
    now=datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec='microseconds')
    tables=build(data,now); metadata={}
    for name,rows in tables.items():
        path=folder/(name+'.csv')
        with path.open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f); w.writerow(COLS[name]); w.writerows(rows)
        metadata[name]={'count':len(rows),'sha256':sha(path)}
    manifest={'decision':'APPROVED','version':VERSION,'run_id':run_id,'batch_id':batch,'source_counts':{k:len(v) for k,v in data.items()},'source_hashes':{k:v['sha256'] for k,v in entries.items()},'s01_run_id':s01_id,'tables':metadata,'generated_at':now}
    p=folder/'handover.json'; p.write_text(json.dumps(manifest,indent=2),encoding='utf-8'); print('APPROVED ANALYTICS HANDOVER:',p); return p

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--source',default='historical'); args=p.parse_args(); transform(args.source)
