import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from benchmark import Server
from checker import run,Client,pair
from experiment import evaluate
from specification import expected_page,audit_pages

class Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.s=Server()
    @classmethod
    def tearDownClass(cls): cls.s.close()
    def execute(self,method='direct',budget=96,**kwargs):
        self.s.controller.reset(**kwargs)
        return evaluate(run(self.s.url,kwargs.get('mode','version'),method,budget),self.s.controller)
    def test_correct_boundaries(self):
        for n in (0,1,4,5,6,10,11,12,37,103):
            for engine in ('offset','keyset'):
                with self.subTest(n=n,engine=engine):
                    r=self.execute(n=n,engine=engine,budget=96)
                    self.assertFalse(r['observed_fault'])
                    self.assertFalse(r['false_alarm'])
                    self.assertTrue(any(g['outcome']=='pass' for g in r['groups']))
    def test_known_model_page(self):
        data=[{'id':3,'score':1},{'id':1,'score':1},{'id':2,'score':0}]
        self.assertEqual(expected_page(data,'keyset',{'size':1,'cursor':'[0,2]'}),([{'id':1,'score':1}],[1,1]))
    def test_genuine_defects(self):
        for engine in ('offset','keyset'):
            for fault in ('skip','repeat','truncate'):
                with self.subTest(engine=engine,fault=fault):
                    r=self.execute(engine=engine,fault=fault)
                    self.assertTrue(r['observed_fault'])
                    self.assertTrue(r['detected'])
    def test_common_omission_is_blind_spot(self):
        for engine in ('offset','keyset'):
            r=self.execute(engine=engine,fault='common_omit')
            self.assertTrue(r['observed_fault'])
            self.assertFalse(r['detected'])
    def test_live_drift_false_alarm(self):
        r=self.execute(schedule='burst')
        self.assertFalse(r['observed_fault'])
        self.assertTrue(r['false_alarm'])
        self.assertFalse(r['groups'][0]['oracle_applicable'])
    def test_guard_and_retry_after_burst(self):
        for method in ('guard','retry'):
            r=self.execute(method=method,schedule='burst')
            self.assertFalse(r['false_alarm'])
            self.assertTrue(any(g['outcome']=='pass' for g in r['groups']))
    def test_aba_monotonic_evidence(self):
        r=self.execute(method='guard',schedule='aba')
        self.assertEqual(r['groups'][0]['reason'],'changed_collection_version')
        self.assertEqual(self.s.controller.state,self.s.controller.initial)
        self.assertEqual(self.s.controller.version,2)
    def test_snapshot_promises_not_waived(self):
        for method in ('guard','abstain','direct','retry'):
            for fault in ('snapshot_leak','snapshot_lie'):
                r=self.execute(method=method,mode='snapshot',schedule='churn',fault=fault)
                self.assertTrue(r['observed_fault'])
                self.assertTrue(r['detected'],(method,fault,r['groups']))
    def test_correct_snapshot_under_changes(self):
        for method in ('guard','direct','retry','abstain'):
            r=self.execute(method=method,mode='snapshot',schedule='churn')
            self.assertFalse(r['observed_fault'])
            self.assertFalse(r['false_alarm'])
    def test_budget_is_inconclusive(self):
        r=self.execute(budget=2)
        self.assertEqual(r['requests'],2)
        self.assertEqual(r['groups'][0]['outcome'],'inconclusive')
        self.assertEqual(r['groups'][0]['reason'],'budget')
    def test_unknown_guard_abstains(self):
        r=self.execute(method='guard',mode='unknown')
        self.assertEqual(r['requests'],0)
        self.assertEqual(r['groups'][0]['outcome'],'inconclusive')
    def test_http_unsupported_expiry_not_pass(self):
        for params,status in (({'size':999},400),({'size':5,'snapshot':'invalid'},410)):
            c=Client(self.s.url,10)
            with self.assertRaisesRegex(Exception,'http_'+str(status)): c.request('/records',params)
            self.assertEqual(len(c.trace),1)
            c.connection.close()
    def test_transport_and_cycle(self):
        class Fake:
            def __init__(self,cycle=False): self.trace=[]; self.cycle=cycle
            def request(self,*args,**kwargs):
                from checker import Stop
                self.trace.append({})
                if not self.cycle: raise Stop('transport')
                return {'items':[{'id':1}],'next':1,'version':0}
        for cycle,reason in ((False,'transport'),(True,'continuation_cycle')):
            g=pair(Fake(cycle),'unknown','direct')
            self.assertEqual(g['reason'],reason)
            self.assertEqual(g['outcome'],'inconclusive')
    def test_no_privileged_imports(self):
        import ast
        tree=ast.parse(Path('src/checker.py').read_text())
        imports=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        self.assertFalse(any(x in imports for x in ('benchmark','specification','experiment')))
    def test_live_model_conformance_all_schedules(self):
        for engine in ('offset','keyset'):
            for schedule in ('none','burst','delete','move','aba','churn'):
                r=self.execute(engine=engine,schedule=schedule)
                self.assertFalse(r['observed_fault'],(engine,schedule))

if __name__=='__main__': unittest.main(verbosity=2)
