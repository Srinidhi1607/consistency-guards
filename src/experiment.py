import argparse
import gzip
import hashlib
import itertools
import json
import os
import platform
import random
import sqlite3
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
from benchmark import Server
from checker import run
from specification import audit_pages

SCENARIOS=[('version','none'),('version','burst'),('version','churn'),('version','aba'),('unknown','burst'),('snapshot','burst'),('snapshot','churn')]
FAULTS=['correct','skip','repeat','truncate','common_omit']
METHODS=['direct','retry','guard','abstain','frozen']

def evaluate(result,controller):
    audit=controller.audit
    bad=audit_pages(audit,controller.engine)
    badset={v['page'] for v in bad}
    page_map={}
    index=0
    for i,t in enumerate(result['trace']):
        if t['path']=='/records' and t.get('status')==200:
            page_map[i]=index
            index+=1
    for g in result['groups']:
        pages=[page_map[i] for i in range(g['trace_start'],g['trace_end']) if i in page_map]
        g['oracle_violation']=any(p in badset for p in pages)
        vers=[audit[p]['expected_version'] for p in pages]
        # Independence from subject-reported versions; monotonic controller commits.
        g['oracle_applicable']=bool(pages) and (controller.mode=='snapshot' or len(set(vers))==1)
        g['valid_comparison']=g['completed'] and g['oracle_applicable'] and g['outcome'] in ('pass','fail')
        g['true_report']=g['reported'] and g['oracle_violation']
        g['false_report']=g['reported'] and not g['oracle_violation']
    result['oracle_violations']=bad
    result['observed_fault']=bool(bad)
    result['detected']=any(g['true_report'] for g in result['groups'])
    result['false_alarm']=any(g['false_report'] for g in result['groups'])
    result['inconclusive_run']=not any(g['valid_comparison'] or g['true_report'] for g in result['groups'])
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--phase',choices=['pilot','main'],required=True)
    p.add_argument('--out',required=True)
    args=p.parse_args()
    out=Path(args.out)
    if out.exists(): raise SystemExit('Refusing to overwrite existing experimental data')
    if args.phase=='main':
        protocol=json.loads(Path('protocol/frozen.json').read_text())
        for file,digest in protocol['source_sha256'].items():
            if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=digest: raise SystemExit('Frozen source mismatch: '+file)
    out.mkdir(parents=True)
    seeds=[900001] if args.phase=='pilot' else list(range(4100,4120))
    budgets=[32,96]
    scenarios=SCENARIOS
    env={'utc_start':datetime.now(timezone.utc).isoformat(),'python':sys.version,'platform':platform.platform(),'processor':platform.processor(),'cpu_count':os.cpu_count(),'sqlite':sqlite3.sqlite_version,'phase':args.phase,'seeds':seeds,'budgets':budgets}
    (out/'environment.json').write_text(json.dumps(env,indent=2))
    server=Server()
    count=0
    started=time.perf_counter()
    try:
        with (out/'runs.jsonl').open('w',encoding='utf-8') as summary, gzip.open(out/'traces.jsonl.gz','wt',encoding='utf-8') as raw:
            for seed,engine,(mode,schedule),budget in itertools.product(seeds,['offset','keyset'],scenarios,budgets):
                faults=FAULTS+(['snapshot_leak','snapshot_lie'] if mode=='snapshot' else [])
                for fault in faults:
                    methods=METHODS.copy()
                    random.Random(f'{seed}/{engine}/{mode}/{schedule}/{fault}/{budget}').shuffle(methods)
                    for method in methods:
                        setup_start=time.perf_counter()
                        server.controller.reset(seed=seed,n=37,engine=engine,mode=mode,schedule=schedule,fault=fault,freeze=method=='frozen')
                        setup_s=time.perf_counter()-setup_start
                        r=run(server.url,mode,'direct' if method=='frozen' else method,budget)
                        evaluate(r,server.controller)
                        config={'seed':seed,'engine':engine,'mode':mode,'schedule':schedule,'fault':fault,'method':method,'budget':budget,'n':37,'setup_s':setup_s,'setup_operations':2,'snapshot_requests':sum(t['path']=='/snapshots' for t in r['trace']),'guard_requests':sum(t['path']=='/version' for t in r['trace'])}
                        rid=f'{seed}-{engine}-{mode}-{schedule}-{fault}-{budget}-{method}'
                        raw.write(json.dumps({'run_id':rid,'config':config,**r,'audit':server.controller.audit,'events':server.controller.events})+'\n')
                        compact={k:v for k,v in r.items() if k not in ('trace','oracle_violations')}
                        summary.write(json.dumps({'run_id':rid,**config,**compact})+'\n')
                        count+=1
                if count%100==0: print(count,round(time.perf_counter()-started,1),flush=True)
    finally: server.close()
    env.update(utc_end=datetime.now(timezone.utc).isoformat(),runs=count,elapsed_s=time.perf_counter()-started)
    (out/'environment.json').write_text(json.dumps(env,indent=2))
    print(json.dumps(env),flush=True)

if __name__=='__main__': main()
