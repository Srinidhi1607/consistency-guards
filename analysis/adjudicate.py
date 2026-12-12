"""Conservative report adjudication, preserving frozen provisional scores.

No checker or subject is re-executed. A page fault in an inapplicable comparison
is not evidence that the metamorphic report detected that fault.
"""
import json,sys
from pathlib import Path
from datetime import datetime,timezone

def adjudicate_row(row):
    row=json.loads(json.dumps(row))
    row['provisional_detected']=row['detected']
    row['provisional_false_alarm']=row['false_alarm']
    for g in row['groups']:
        g['provisional_true_report']=g['true_report']
        g['provisional_false_report']=g['false_report']
        g['unsupported_report']=g['reported'] and not g['oracle_applicable']
        # Oracle applicability means the contract warrants cross-page obligations.
        # Early public snapshot-obligation violations have oracle_applicable=True.
        g['true_report']=g['reported'] and g['oracle_violation'] and g['oracle_applicable']
        g['false_report']=g['reported'] and not g['true_report']
    row['detected']=any(g['true_report'] for g in row['groups'])
    row['false_alarm']=any(g['false_report'] for g in row['groups'])
    row['inconclusive_run']=not any(g['valid_comparison'] or g['true_report'] for g in row['groups'])
    return row

def main():
    source=Path(sys.argv[1] if len(sys.argv)>1 else 'data/main/runs.jsonl')
    out=Path(sys.argv[2] if len(sys.argv)>2 else 'analysis/adjudicated/runs.jsonl')
    out.parent.mkdir(parents=True,exist_ok=True)
    rows=[adjudicate_row(json.loads(x)) for x in source.read_text().splitlines()]
    out.write_text(''.join(json.dumps(x)+'\n' for x in rows))
    report={'utc':datetime.now(timezone.utc).isoformat(),'source':str(source),'rows':len(rows),'changed_detection_runs':sum(r['detected']!=r['provisional_detected'] for r in rows),'changed_false_alarm_runs':sum(r['false_alarm']!=r['provisional_false_alarm'] for r in rows),'rule':'reported and oracle_violation and oracle_applicable'}
    (out.parent/'adjudication.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
if __name__=='__main__':main()
