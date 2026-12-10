import unittest
from decimal import Decimal
from pipeline.transformation.transform_snapshot import build, amount, COLS

NOW='2026-12-10T00:00:00'
def fixture():
    t='2026-10-18T00:00:00'
    return {'users':[dict(id='1',location='Test',status='Active',created_at=t)],'prepaid_plans':[dict(id='2',plan_code='X',plan_name='Synthetic',amount='100',validity_days='30',status='Active')], 'prepaid_transactions':[dict(id='3',user_id='1',plan_id='2',transaction_date=t,status='Completed',amount='100',payment_method='cash')], 'load_requests':[dict(id='4',user_id='1',plan_id='2',created_at=t,status='Completed',payment_status='paid',amount='100',payment_method='cash')], 'tickets':[dict(id='5',user_id='1',category='Test issue',status='Resolved',created_at=t)], 'technician_requests':[dict(id='6',user_id='1',screen_issue='Test issue',status='Completed',created_at=t)], 'troubleshoot_outcomes':[dict(id='7',user_id='1',issue_id='test',issue_label='Test issue',outcome='resolved',created_at=t,session_id='session',standardized_model_name='Test',canonical_model_id='test')], 'support_incidents':[dict(id='8',issue_key='test',issue_label='Test issue',status='candidate',created_at=t,location='Test')]}

class SnapshotTests(unittest.TestCase):
    def test_eight_source_coverage(self):
        data=build(fixture(),NOW)
        self.assertEqual(len(data['fact_transaction_activity']),2)
        self.assertEqual(len(data['fact_support_activity']),4)
        for table,rows in data.items(): self.assertTrue(all(len(r)==len(COLS[table]) for r in rows))
    def test_revenue_not_double_counted(self):
        summary=build(fixture(),NOW)['daily_analytics_summary'][0]
        self.assertEqual(Decimal(summary[2]),Decimal('100'))
        self.assertEqual(summary[1],1)
        self.assertEqual(summary[3],1)
    def test_unmatched_parent_stops(self):
        data=fixture(); data['tickets'][0]['user_id']='999'
        with self.assertRaisesRegex(ValueError,'Unmatched'): build(data,NOW)
    def test_money_precision(self):
        self.assertEqual(amount('0.10'),10)
        with self.assertRaises(ValueError): amount('1.001')
    def test_session_deduplication(self):
        data=fixture(); data['troubleshoot_outcomes'].append(dict(data['troubleshoot_outcomes'][0],id='9'))
        row=build(data,NOW)['daily_analytics_summary'][0]
        self.assertEqual(row[10],1); self.assertEqual(row[11],1)
