"""Evaluator-only model: list enumeration, no SQL or checker imports."""
import json

def expected_page(state, engine, query):
    ordered = sorted(state, key=lambda r:(r['score'],r['id']))
    size = int(query['size'])
    cursor = json.loads(query['cursor']) if 'cursor' in query else None
    if engine == 'offset':
        start = int(cursor) if cursor is not None else 0
        eligible = [r for index,r in enumerate(ordered) if index >= start]
    else:
        start = 0
        eligible = [r for r in ordered if cursor is None or (r['score'],r['id']) > tuple(cursor)]
    items = eligible[:size]
    nxt = None
    if len(eligible) > size:
        nxt = start+size if engine == 'offset' else [items[-1]['score'],items[-1]['id']]
    return items,nxt

def audit_pages(audit,engine):
    violations=[]
    for index,entry in enumerate(audit):
        items,nxt = expected_page(entry['expected_state'],engine,entry['query'])
        r=entry['response']
        reasons=[]
        if items != r['items']: reasons.append('items')
        if nxt != r['next']: reasons.append('continuation')
        if r['version'] is not None and r['version'] != entry['expected_version']: reasons.append('version')
        if reasons: violations.append({'page':index,'reasons':reasons,'expected_items':items,'expected_next':nxt})
    return violations
