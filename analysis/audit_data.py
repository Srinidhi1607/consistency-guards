"""Recompute all saved evaluations and verify traces/events without checker decisions."""
import gzip,json,sys,hashlib,random
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from specification import audit_pages

def audit(folder,expected):
    folder=Path(folder)
    summaries={r['run_id']:r for r in map(json.loads,(folder/'runs.jsonl').read_text().splitlines())}
    assert len(summaries)==expected,(len(summaries),expected)
    counts=Counter(); examples={}; seen=set()
    with gzip.open(folder/'traces.jsonl.gz','rt',encoding='utf-8') as f:
        for line in f:
            r=json.loads(line); rid=r['run_id']; assert rid not in seen; seen.add(rid)
            s=summaries[rid]; config=r['config']; trace=r['trace']; pages=r['audit']
            assert len(trace)==s['requests']<=s['budget']
            assert len(pages)==sum(t['path']=='/records' and t.get('status')==200 for t in trace)
            assert audit_pages(pages,config['engine'])==r['oracle_violations']
            pindex=0
            snapshots={}
            rng=random.Random(config['seed'])
            initial=[{'id':i+1,'score':rng.randrange(max(1,config['n']//3))} for i in range(config['n'])]
            history={0:initial,**{e['version']:e['state'] for e in r['events']}}
            page_map={}
            for trace_index,t in enumerate(trace):
                counts['requests']+=1
                if t.get('status',0)>=400 or 'error' in t: counts['http_or_transport_errors']+=1
                if t['path']=='/snapshots' and 'response' in t:
                    snapshots[t['response']['snapshot']]=t['response']['version']
                if t['path']=='/records' and t.get('status')==200:
                    page_map[trace_index]=pindex
                    p=pages[pindex]; pindex+=1
                    assert p['response']==t['response'] and p['query']=={k:str(v) for k,v in t['params'].items()}
                    assert p['expected_state']==history[p['expected_version']]
                    if p['query'].get('snapshot'):
                        assert p['expected_version']==snapshots[p['query']['snapshot']]
            for index,event in enumerate(r['events']):
                assert event['version']==index+1
                assert event['after_page']>=1
                if index:
                    prev={x['id']:x['score'] for x in r['events'][index-1]['state']}
                    curr={x['id']:x['score'] for x in event['state']}
                    if event['op']=='insert': assert len(curr)==len(prev)+1 and set(prev)<set(curr)
                    if event['op']=='delete': assert len(curr)==len(prev)-1 and set(curr)<set(prev)
            violating_pages={v['page'] for v in r['oracle_violations']}
            for g in r['groups']:
                assert 0<=g['trace_start']<=g['trace_end']<=len(trace)
                local_pages=[page_map[i] for i in range(g['trace_start'],g['trace_end']) if i in page_map]
                assert g['oracle_violation']==any(i in violating_pages for i in local_pages)
                expected_versions={pages[i]['expected_version'] for i in local_pages}
                assert g['oracle_applicable']==(bool(local_pages) and (config['mode']=='snapshot' or len(expected_versions)==1))
                assert not (g['outcome']=='pass' and not g['completed'])
                assert g['true_report']==(g['reported'] and g['oracle_violation'])
                assert g['false_report']==(g['reported'] and not g['oracle_violation'])
                counts['groups']+=1
            assert r['false_alarm']==s['false_alarm']==any(g['false_report'] for g in r['groups'])
            assert r['detected']==s['detected']==any(g['true_report'] for g in r['groups'])
            assert r['observed_fault']==s['observed_fault']==bool(r['oracle_violations'])
            if config['fault']=='correct': assert not r['oracle_violations']
            counts['runs']+=1
            for key,condition in [('correct_static',config['fault']=='correct' and config['schedule']=='none' and config['method']=='direct'),('genuine_skip',config['fault']=='skip' and config['schedule']=='none' and r['detected']),('legitimate_live_change',config['fault']=='correct' and r['false_alarm']),('snapshot_truthful',config['fault']=='snapshot_leak' and config['method']=='guard' and r['detected']),('snapshot_lie',config['fault']=='snapshot_lie' and config['method']=='guard' and r['detected']),('missed_common_omission',config['fault']=='common_omit' and config['schedule']=='none' and not r['detected'])]:
                if condition and key not in examples: examples[key]=r
    assert seen==set(summaries)
    out=Path('analysis/audit');out.mkdir(parents=True,exist_ok=True)
    for key,r in examples.items(): (out/(key+'.json')).write_text(json.dumps(r,indent=2))
    result={'dataset':str(folder),'checks':'all rows, all pages recomputed; no human review','counts':dict(counts),'counterexamples':{k:r['run_id'] for k,r in examples.items()},'data_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.iterdir() if f.is_file()}}
    (out/'report.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
if __name__=='__main__': audit(sys.argv[1] if len(sys.argv)>1 else 'data/main',int(sys.argv[2]) if len(sys.argv)>2 else 15600)
