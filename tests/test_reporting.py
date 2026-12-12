"""Post-freeze checks of reported denominators, not new experimental treatments."""
import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis'))
from analyze_results import metrics,contrasts
from adjudicate import adjudicate_row

def row(seed=1,method='guard',fault='correct',detected=False):
    return dict(seed=seed,method=method,fault=fault,detected=detected,false_alarm=False,observed_fault=False,
                engine='offset',budget=96,requests=0,elapsed_s=0,setup_s=0,snapshot_requests=0,guard_requests=0,
                inconclusive_run=True,groups=[dict(outcome='inconclusive',completed=False,oracle_applicable=False,valid_comparison=False,reported=False,true_report=False)])

class Reporting(unittest.TestCase):
    def test_unrelated_fault_does_not_validate_inapplicable_report(self):
        r=row(fault='common_omit',detected=True)
        r['groups'][0].update(outcome='fail',reported=True,true_report=True,false_report=False,oracle_violation=True)
        corrected=adjudicate_row(r)
        self.assertFalse(corrected['detected'])
        self.assertTrue(corrected['groups'][0]['unsupported_report'])
        self.assertTrue(corrected['provisional_detected'])
    def test_applicable_snapshot_obligation_retains_credit(self):
        r=row(fault='snapshot_leak',detected=True)
        r['groups'][0].update(outcome='fail',reason='snapshot_contract',reported=True,true_report=True,false_report=False,oracle_violation=True,oracle_applicable=True)
        self.assertTrue(adjudicate_row(r)['detected'])
    def test_abstention_is_not_a_pass(self):
        m=metrics([row(),row(fault='skip')])
        self.assertEqual((m['inc_n'],m['groups_N'],m['valid_n']),(2,2,0))
        self.assertEqual((m['detection_n'],m['detection_N'],m['triggered_n']),(0,1,0))
        self.assertEqual((m['false_alarm_n'],m['false_alarm_N']),(0,1))
        self.assertIsNone(m['precision'])
    def test_report_denominator(self):
        r=row(fault='skip',detected=True)
        r['groups'][0].update(outcome='fail',reported=True,true_report=True)
        m=metrics([r])
        self.assertEqual(m['precision'],1)
        self.assertEqual(m['valid_n'],0) # early obligation failure, not equality completion
    def test_seed_cluster_effect(self):
        # Every selected seed has identical paired effects; exact intervals must collapse.
        data=[]
        for seed in range(5):
            for engine in ('offset','keyset'):
                for method in ('direct','retry','abstain','guard'):
                    for fault in ('correct','skip'):
                        r=row(seed,method,fault,detected=method=='guard' and fault!='correct')
                        r['engine']=engine;data.append(r)
        effects=contrasts(data)
        target=next(x for x in effects if x['engine']=='both' and x['metric']=='detected' and x['contrast']=='guard-direct')
        self.assertEqual((target['difference_pp'],target['low_pp'],target['high_pp']),(100,100,100))
        self.assertEqual(target['seeds'],5)

if __name__=='__main__':unittest.main()
