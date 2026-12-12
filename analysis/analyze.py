"""Generate all tables/figures from saved summaries; seed-cluster paired intervals."""
import argparse
import csv
import json
import statistics
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

METHODS=['direct','retry','guard','abstain','frozen']
def load(path): return [json.loads(x) for x in Path(path).read_text().splitlines()]
def write_csv(path,rows):
    if not rows: return
    with Path(path).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def metrics(rows):
    correct=[r for r in rows if r['fault']=='correct']
    faulty=[r for r in rows if r['fault']!='correct']
    groups=[g for r in rows for g in r['groups']]
    reports=[g for g in groups if g['reported']]
    return dict(runs=len(rows),false_alarm_n=sum(r['false_alarm'] for r in correct),false_alarm_N=len(correct),
                detection_n=sum(r['detected'] for r in faulty),detection_N=len(faulty),
                triggered_n=sum(r['observed_fault'] for r in faulty),
                inc_n=sum(g['outcome']=='inconclusive' for g in groups),groups_N=len(groups),
                complete_n=sum(g['completed'] for g in groups),applicable_n=sum(g['completed'] and g['oracle_applicable'] for g in groups),
                valid_n=sum(g['valid_comparison'] for g in groups),report_n=len(reports),true_report_n=sum(g['true_report'] for g in reports),
                precision=sum(g['true_report'] for g in reports)/len(reports) if reports else None,
                median_requests=statistics.median(r['requests'] for r in rows),requests=sum(r['requests'] for r in rows),
                median_elapsed_ms=statistics.median(r['elapsed_s'] for r in rows)*1000,
                median_setup_ms=statistics.median(r['setup_s'] for r in rows)*1000,
                snapshot_requests=sum(r['snapshot_requests'] for r in rows),guard_requests=sum(r['guard_requests'] for r in rows),
                unused_requests=sum(r['budget']-r['requests'] for r in rows),
                inc_runs=sum(r['inconclusive_run'] for r in rows))
def tables(data,keys):
    buckets=defaultdict(list)
    for r in data: buckets[tuple(r[k] for k in keys)].append(r)
    return [dict(zip(keys,k),**metrics(rows)) for k,rows in sorted(buckets.items())]
def contrasts(data):
    output=[]
    for budget in sorted({r['budget'] for r in data}):
        for engine in ('offset','keyset','both'):
            for metric,faultfilter in [('false_alarm',lambda r:r['fault']=='correct'),('detected',lambda r:r['fault']!='correct')]:
                for base in ('direct','retry','abstain'):
                    subset=[r for r in data if r['budget']==budget and (engine=='both' or r['engine']==engine) and faultfilter(r) and r['method'] in ('guard',base)]
                    byseed=defaultdict(lambda:defaultdict(list))
                    for r in subset: byseed[r['seed']][r['method']].append(int(r[metric]))
                    diffs=np.array([np.mean(v['guard'])-np.mean(v[base]) for _,v in sorted(byseed.items())])
                    rng=np.random.default_rng(20260914)
                    boot=rng.choice(diffs,(5000,len(diffs)),replace=True).mean(axis=1)
                    low,high=np.quantile(boot,[.025,.975])
                    output.append(dict(budget=budget,engine=engine,metric=metric,contrast='guard-'+base,seeds=len(diffs),difference_pp=100*diffs.mean(),low_pp=100*low,high_pp=100*high))
    return output
def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',default='data/main/runs.jsonl'); p.add_argument('--out',default='analysis/results'); args=p.parse_args()
    data=load(args.input); out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    assert len({r['run_id'] for r in data})==len(data)
    assert all(r['requests']<=r['budget'] for r in data)
    summary=tables(data,['budget','method'])
    stratified=tables(data,['budget','engine','mode','schedule','method'])
    write_csv(out/'summary.csv',summary)
    write_csv(out/'stratified.csv',stratified)
    write_csv(out/'faults.csv',tables(data,['budget','engine','mode','schedule','fault','method']))
    write_csv(out/'paired_effects.csv',contrasts(data))
    reasons=Counter((r['method'],g['reason']) for r in data for g in r['groups'])
    write_csv(out/'reasons.csv',[dict(method=m,reason=s,n=n) for (m,s),n in sorted(reasons.items())])
    unique=[]
    for m in METHODS:
        for b in sorted({r['budget'] for r in data}):
            rs=[r for r in data if r['method']==m and r['budget']==b and r['fault']!='correct']
            unique.append(dict(method=m,budget=b,detected_families=','.join(sorted({r['fault'] for r in rs if r['detected']})),
                               detected_engine_family_pairs=len({(r['engine'],r['fault']) for r in rs if r['detected']}),family_N=6,engine_family_N=12))
    write_csv(out/'family_coverage.csv',unique)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    fig,axes=plt.subplots(1,3,figsize=(10,3.3),layout='constrained')
    primary={r['method']:r for r in summary if r['budget']==96}
    colors=['#444444','#999999','#0072B2','#E69F00','#009E73']
    for ax,num,den,label in zip(axes,['false_alarm_n','detection_n','valid_n'],['false_alarm_N','detection_N','groups_N'],['False alarms on correct runs (%)','Detection on faulty-variant runs (%)','Valid comparisons per attempt (%)']):
        vals=[100*primary[m][num]/primary[m][den] for m in METHODS]
        ax.bar(range(5),vals,color=colors,hatch=['','//','','xx','..'])
        ax.set_xticks(range(5),METHODS,rotation=35,ha='right'); ax.set_ylim(0,105); ax.set_ylabel(label)
        for i,v in enumerate(vals): ax.text(i,v+2,f'{v:.1f}',ha='center',fontsize=8)
    fig.savefig(out/'Fig1.png',dpi=220); fig.savefig(out/'Fig1.pdf'); plt.close(fig)
    scens=sorted({(r['mode'],r['schedule']) for r in data})
    fig,axes=plt.subplots(2,1,figsize=(9,5.8),layout='constrained')
    for ax,engine in zip(axes,('offset','keyset')):
        mat=[]
        for m in METHODS:
            mat.append([next(r['detection_n']/r['detection_N'] for r in stratified if (r['budget'],r['engine'],r['mode'],r['schedule'],r['method'])==(96,engine,mode,sched)) for mode,sched in scens])
        ax.imshow(mat,vmin=0,vmax=1,cmap='Blues',aspect='auto')
        ax.set_yticks(range(5),METHODS); ax.set_xticks(range(len(scens)),[a+'\n'+b for a,b in scens]); ax.set_ylabel(engine)
        for i,row in enumerate(mat):
            for j,v in enumerate(row): ax.text(j,i,f'{100*v:.0f}%',ha='center',va='center',color='white' if v>.6 else 'black')
    fig.savefig(out/'Fig2.png',dpi=220); fig.savefig(out/'Fig2.pdf'); plt.close(fig)
    print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
