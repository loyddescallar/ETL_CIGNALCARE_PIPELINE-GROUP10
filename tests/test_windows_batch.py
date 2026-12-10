import unittest
from pipeline.run_windows_batch import execute

class WindowsBatchTests(unittest.TestCase):
    def test_stage_order_and_lineage(self):
        calls=[]
        def invoke(stage,value):
            calls.append((stage,value)); return stage+'-id'
        result=execute('historical',invoke)
        self.assertEqual(calls,[('extract','historical'),('transform','extract-id'),('load','transform-id'),('verify','load-id')])
        self.assertEqual(len(result),4)
    def test_failure_blocks_downstream(self):
        calls=[]
        def invoke(stage,value):
            calls.append(stage)
            if stage=='transform': raise ValueError('Synthetic failure')
            return 'batch'
        with self.assertRaises(ValueError): execute('historical',invoke)
        self.assertEqual(calls,['extract','transform'])
