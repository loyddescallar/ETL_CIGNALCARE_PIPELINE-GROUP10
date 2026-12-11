"""Read-only local business dashboard; no raw customer records or credentials exported."""
import argparse
import json
import os
from decimal import Decimal
from datetime import datetime, timezone
from pathlib import Path
import webbrowser
import psycopg
from psycopg.conninfo import conninfo_to_dict
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'state' / 'final_dashboard'
TABLES = ('dim_date','dim_subscriber','dim_plan','dim_issue','fact_transaction_activity','fact_support_activity','daily_analytics_summary')
FIELDS = ('summary_date','total_transactions','total_transaction_amount','total_load_requests','paid_load_requests','fulfilled_load_requests','total_tickets','resolved_tickets','pending_tickets','technician_escalations','troubleshooting_sessions','self_service_resolved','incident_records')

def require(ok, message):
    if not ok: raise ValueError(message)

def cents(value):
    d = Decimal(value) * 100
    require(d.is_finite() and d == d.to_integral_value() and 0 <= d <= 9007199254740991, 'Invalid dashboard amount')
    return int(d)

def collect():
    dsn = dotenv_values(ROOT / '.env').get('WAREHOUSE_DATABASE_URL')
    require(bool(dsn), 'Missing local warehouse configuration')
    cfg = conninfo_to_dict(dsn)
    require(cfg.get('host') == '127.0.0.1' and cfg.get('hostaddr','127.0.0.1') == '127.0.0.1' and cfg.get('dbname') == 'cignalcare_warehouse' and not cfg.get('service'), 'Only the existing local analytics warehouse is supported')
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        require(conn.execute('SELECT current_database()').fetchone()[0] == 'cignalcare_warehouse', 'Unsafe database')
        conn.execute("SET LOCAL statement_timeout='30s'")
        audit = conn.execute('SELECT a.run_id,a.batch_id,a.loaded_at,a.counts FROM analytics.current_snapshot c JOIN analytics.snapshot_audit a USING(run_id)').fetchone()
        require(audit is not None, 'No approved committed snapshot')
        counts = {name: conn.execute('SELECT COUNT(*) FROM analytics.' + name).fetchone()[0] for name in TABLES}
        require(counts == audit[3], 'Current warehouse counts do not reconcile to audit')
        raw = conn.execute('SELECT ' + ','.join(FIELDS) + ' FROM analytics.daily_analytics_summary ORDER BY summary_date').fetchall()
        require(bool(raw), 'No analytical summary rows')
        rows = []
        for row in raw:
            item = dict(zip(FIELDS,row)); item['summary_date'] = item['summary_date'].isoformat(); item['total_transaction_amount'] = cents(item['total_transaction_amount']); rows.append(item)
        fact = conn.execute("SELECT COUNT(*),COALESCE(SUM(amount),0) FROM analytics.fact_transaction_activity WHERE source_type='prepaid_transactions' AND is_completed").fetchone()
        require(sum(r['total_transactions'] for r in rows)==fact[0] and sum(r['total_transaction_amount'] for r in rows)==cents(fact[1]), 'Completed transaction revenue/count failed reconciliation')
        require(all(r['resolved_tickets'] + r['pending_tickets']==r['total_tickets'] for r in rows), 'Ticket summary failed reconciliation')
        tickets = conn.execute("SELECT COUNT(*), COUNT(*) FILTER(WHERE is_resolved) FROM analytics.fact_support_activity WHERE source_type='tickets'").fetchone()
        require(sum(r['total_tickets'] for r in rows)==tickets[0] and sum(r['resolved_tickets'] for r in rows)==tickets[1], 'Ticket facts failed reconciliation')
        require(counts['dim_date']==len(rows) and counts['daily_analytics_summary']==len(rows), 'Date summary count mismatch')
    return {'run_id':audit[0],'batch_id':audit[1],'loaded_at':audit[2].isoformat(),'generated_at':datetime.now(timezone.utc).isoformat(),'counts':counts,'rows':rows,'scope':'Historical academic demonstration; includes demo-seeded records. Not independently verified current business performance.'}

TEMPLATE = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CignalCare+ | Business Analytics</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f8;color:#203147;font:15px system-ui,sans-serif}header{background:#172b43;color:white;padding:32px max(24px,calc((100vw - 1200px)/2));border-bottom:5px solid #cc343e}h1{font-size:30px;margin:0 0 8px}h2{font-size:19px;margin:0 0 15px}h3{font-size:15px;margin:0 0 10px}.sub{color:#c9d5e4}main{max-width:1250px;margin:auto;padding:22px}.notice{background:#fff7e6;border:1px solid #e5c988;padding:14px;border-radius:10px;margin-bottom:18px}.filters,.panel,.kpi{background:white;border:1px solid #dce3ed;border-radius:12px;padding:20px}.filters{display:flex;flex-wrap:wrap;gap:16px;align-items:end;margin-bottom:18px}label{display:grid;gap:5px;font-weight:600}input,button{font:inherit;padding:9px;border:1px solid #c5ceda;border-radius:6px}button{background:#213e60;color:white;cursor:pointer}.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:18px}.kpi span{display:block;color:#56677b;font-size:13px}.kpi strong{display:block;font-size:27px;margin:8px 0;color:#172b43;font-variant-numeric:tabular-nums}.kpi small{color:#657588}.two{display:grid;grid-template-columns:1.5fr 1fr;gap:16px;margin-bottom:16px}.panel{margin-bottom:16px}.bars{height:220px;display:flex;gap:3px;align-items:end;border-bottom:1px solid #adbacb;padding:8px 0}.bar{flex:1;background:#367fb0;min-width:2px;border-radius:3px 3px 0 0}.axis{display:flex;justify-content:space-between;color:#657588;margin-top:8px;font-size:12px}.metric{margin:13px 0}.metric>div:first-child{display:flex;justify-content:space-between;gap:8px}.track{height:10px;background:#e6edf4;border-radius:6px;margin:6px 0;overflow:hidden}.fill{height:100%;background:#267a86}.fill.pending{background:#b16b23}.scroll{overflow:auto;max-height:390px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{padding:10px;border-bottom:1px solid #e3e8ee;text-align:right;white-space:nowrap}th{background:#edf2f7;position:sticky;top:0}th:first-child,td:first-child{text-align:left}.muted{color:#657588;font-size:13px}.counts{display:flex;gap:12px;flex-wrap:wrap}.counts span{background:#edf2f7;border-radius:6px;padding:8px;font-size:12px}.lineage{overflow-wrap:anywhere}footer{color:#56677b;font-size:12px;padding:12px 0}@media(max-width:850px){.cards{grid-template-columns:repeat(2,1fr)}.two{grid-template-columns:1fr}}@media(max-width:480px){.cards{grid-template-columns:1fr}main{padding:12px}}
</style></head><body><header><h1>CignalCare+ | Business Analytics</h1><div class="sub">Descallar Satellite Services · Analytics Application · Group 10</div></header><main><div class="notice" id="scope"></div><div class="filters"><label>From<input id="start" type="date"></label><label>To<input id="end" type="date"></label><button id="reset" type="button">Reset date range</button><span id="range" class="muted"></span></div><section class="cards" id="cards"></section><div class="two"><section class="panel"><h2>Daily completed transaction revenue</h2><div class="muted" id="scale"></div><div id="bars" class="bars" aria-label="Daily revenue bar chart"></div><div class="axis"><span id="first"></span><span id="last"></span></div><p class="muted">Completed prepaid transactions only; load requests are not counted a second time.</p></section><section class="panel"><h2>Service workload and outcomes</h2><div id="work"></div><h3>Decision support</h3><div id="insights" class="muted"></div></section></div><section class="panel"><h2>Daily analytical summary</h2><div class="scroll"><table><thead><tr><th>Date</th><th>Transactions</th><th>Revenue</th><th>Load requests</th><th>Tickets</th><th>Pending</th><th>Technician requests</th><th>Self-service sessions</th></tr></thead><tbody id="daily"></tbody></table></div></section><section class="panel"><h2>Snapshot lineage and reconciliation</h2><div class="counts" id="counts"></div><p id="lineage" class="muted lineage"></p></section><footer>Generated locally from the committed PostgreSQL analytics snapshot in a read-only transaction. No customer-level records are included.</footer></main><script id="payload" type="application/json">__PAYLOAD__</script><script>
const data=JSON.parse(document.getElementById('payload').textContent), $=id=>document.getElementById(id), money=n=>new Intl.NumberFormat('en-PH',{style:'currency',currency:'PHP'}).format(n/100), fmt=n=>new Intl.NumberFormat('en-PH').format(n), first=data.rows[0].summary_date,last=data.rows.at(-1).summary_date;
function node(tag,cls,txt){const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e;}
function metric(label,value,max,kind){const wrap=node('div','metric'), top=node('div');top.append(node('span','',label),node('strong','',fmt(value)));const track=node('div','track'),fill=node('div','fill '+(kind||''));fill.style.width=(max?100*value/max:0)+'%';track.append(fill);wrap.append(top,track);return wrap;}
function render(){const rows=data.rows.filter(r=>r.summary_date >= $('start').value && r.summary_date <= $('end').value), sum=k=>rows.reduce((s,r)=>s+r[k],0);$('range').textContent=rows.length+' reporting days in selection';$('cards').replaceChildren();for(const [name,v,hint] of [['Completed revenue',money(sum('total_transaction_amount')),'Prepaid transactions only'],['Completed transactions',fmt(sum('total_transactions')),'Completed prepaid activity'],['Load requests',fmt(sum('total_load_requests')),'Separate operational activity'],['Support tickets',fmt(sum('total_tickets')),'Resolved and pending']]){const card=node('div','kpi');card.append(node('span','',name),node('strong','',v),node('small','',hint));$('cards').append(card)}const max=Math.max(0,...rows.map(r=>r.total_transaction_amount));$('bars').replaceChildren();for(const r of rows){const bar=node('div','bar');bar.style.height=(max?100*r.total_transaction_amount/max:0)+'%';bar.title=r.summary_date+' — '+money(r.total_transaction_amount);$('bars').append(bar)}$('scale').textContent='Maximum daily revenue: '+money(max);$('first').textContent=rows[0]?.summary_date||'No records';$('last').textContent=rows.at(-1)?.summary_date||'';const pending=sum('pending_tickets'),resolved=sum('resolved_tickets'),tickets=sum('total_tickets'),tech=sum('technician_escalations'),sessions=sum('troubleshooting_sessions'),selfResolved=sum('self_service_resolved'),requests=sum('total_load_requests'),fulfilled=sum('fulfilled_load_requests');$('work').replaceChildren(metric('Resolved tickets',resolved,tickets),metric('Pending tickets',pending,tickets,'pending'),metric('Fulfilled load requests',fulfilled,requests),metric('Resolved self-service sessions',selfResolved,sessions));$('insights').textContent=rows.length?`Review ${fmt(pending)} pending tickets and ${fmt(tech)} technician requests for workload planning. Compare fulfilled requests with total requests (${fmt(fulfilled)}/${fmt(requests)}). Use daily revenue peaks for staffing review; do not treat these historical demonstration values as a current forecast.`:'No summary records in the selected date range.';$('daily').replaceChildren();for(const r of rows){const tr=node('tr');for(const x of [r.summary_date,fmt(r.total_transactions),money(r.total_transaction_amount),fmt(r.total_load_requests),fmt(r.total_tickets),fmt(r.pending_tickets),fmt(r.technician_escalations),fmt(r.troubleshooting_sessions)])tr.append(node('td','',x));$('daily').append(tr)}}
$('scope').textContent=data.scope;$('lineage').textContent='Batch '+data.batch_id+' | Run '+data.run_id+' | Loaded '+data.loaded_at+' | Generated '+data.generated_at+' | Audit counts, revenue and ticket reconciliation: PASS';for(const [k,v] of Object.entries(data.counts))$('counts').append(node('span','',k+': '+fmt(v)));for(const id of ['start','end']){$(id).min=first;$(id).max=last;$(id).addEventListener('change',render)}function reset(){$('start').value=first;$('end').value=last;render()}$('reset').addEventListener('click',reset);reset();
</script></body></html>'''

def render(data):
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return TEMPLATE.replace('__PAYLOAD__',payload)

def main():
    p=argparse.ArgumentParser();p.add_argument('--open',action='store_true');a=p.parse_args()
    try:
        data=collect(); OUT.mkdir(parents=True,exist_ok=True); output=OUT/'index.html';output.write_text(render(data),encoding='utf-8')
        receipt={'status':'PASS','mode':'read-only local historical dashboard','generated_at':data['generated_at'],'run_id':data['run_id'],'batch_id':data['batch_id'],'counts':data['counts'],'daily_rows':len(data['rows']),'revenue_reconciled':True,'tickets_reconciled':True,'output':str(output.relative_to(ROOT))}
        (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,indent=2));print('PASS: Dashboard generated from actual committed warehouse; no database writes.')
        if a.open: webbrowser.open(output.as_uri())
        return 0
    except Exception as e:
        print('STOP: Dashboard generation failed:',type(e).__name__)
        if isinstance(e,ValueError): print(str(e))
        return 1
if __name__=='__main__': raise SystemExit(main())
