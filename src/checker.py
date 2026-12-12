"""Black-box client: only HTTP responses and public contracts; no evaluator imports."""
import json
import time
import urllib.request
import urllib.error
import http.client
import socket
from urllib.parse import urlencode

class Stop(Exception): pass

class Client:
    def __init__(self,url,budget,timeout=2):
        self.url,self.budget,self.timeout=url,budget,timeout
        self.trace=[]
        from urllib.parse import urlparse
        parsed=urlparse(url)
        self.connection=http.client.HTTPConnection(parsed.hostname,parsed.port,timeout=timeout)
    def request(self,path,params=None,method='GET'):
        if len(self.trace)>=self.budget: raise Stop('budget')
        url=self.url+path+('?' + urlencode(params) if params else '')
        start=time.perf_counter()
        entry={'path':path,'params':params or {},'method':method}
        try:
            target=path+('?' + urlencode(params) if params else '')
            self.connection.request(method,target)
            if self.connection.sock: self.connection.sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            r=self.connection.getresponse()
            body=json.loads(r.read())
            entry.update(status=r.status,response=body)
            if r.status>=400: raise Stop('http_'+str(r.status))
        except urllib.error.HTTPError as e:
            entry.update(status=e.code,error='http_error')
            raise Stop('http_'+str(e.code))
        except (TimeoutError,urllib.error.URLError,OSError,http.client.HTTPException) as e:
            entry['error']=type(e).__name__
            raise Stop('transport')
        finally:
            entry['elapsed_s']=time.perf_counter()-start
            self.trace.append(entry)
        return body

def pair(client,mode,method):
    start=len(client.trace)
    g={'trace_start':start,'outcome':'inconclusive','reason':None,'completed':False,'reported':False}
    try:
        if method == 'abstain' and mode != 'snapshot':
            g['reason']='unknown_shared_view'
            return g
        before=None
        if method == 'guard' and mode == 'unknown':
            g['reason']='unknown_shared_view'
            return g
        if method == 'guard' and mode == 'version': before=client.request('/version')['version']
        token=None
        promised=None
        if mode == 'snapshot':
            snap=client.request('/snapshots',method='POST')
            token,promised=snap['snapshot'],snap['version']
        traversals=[]
        versions=[]
        for size in (5,11):
            ids=[]
            cursor=None
            seen=set()
            while True:
                params={'size':size}
                if token: params['snapshot']=token
                if cursor is not None: params['cursor']=json.dumps(cursor,separators=(',',':'))
                r=client.request('/records',params)
                versions.append(r['version'])
                ids.extend(x['id'] for x in r['items'])
                # A public snapshot obligation outranks applicability, for every treatment.
                if token and (r['snapshot'] != token or r['version'] != promised):
                    g.update(outcome='fail',reason='snapshot_contract',reported=True)
                    return g
                cursor=r['next']
                if cursor is None: break
                sig=json.dumps(cursor)
                if sig in seen: raise Stop('continuation_cycle')
                seen.add(sig)
            traversals.append(ids)
        g['completed']=True
        if method == 'guard' and mode == 'version':
            after=client.request('/version')['version']
            if before != after or any(v != before for v in versions):
                g['reason']='changed_collection_version'
                return g
        duplicates=any(len(t)!=len(set(t)) for t in traversals)
        different=traversals[0]!=traversals[1]
        reason='duplicate' if duplicates else 'equality' if different else 'equal'
        g.update(outcome='fail' if duplicates or different else 'pass',reason=reason,reported=duplicates or different)
    except Stop as e: g['reason']=str(e)
    finally: g['trace_end']=len(client.trace)
    return g

def run(url,mode,method,budget):
    client=Client(url,budget)
    groups=[]
    start=time.perf_counter()
    while len(client.trace)<budget:
        group=pair(client,mode,method)
        groups.append(group)
        if method == 'retry' and group['outcome']=='fail':
            # Three consecutive failing pairs with the same violation class.
            candidates=[group]
            for _ in range(2):
                again=pair(client,mode,method)
                groups.append(again)
                candidates.append(again)
                if again['outcome']!='fail' or again['reason']!=group['reason']: break
            confirmed=len(candidates)==3 and all(g['outcome']=='fail' and g['reason']==group['reason'] for g in candidates)
            for g in candidates:
                g['reported']=False
                g['retry_confirmed']=confirmed
            if confirmed: candidates[-1]['reported']=True
            else:
                for g in candidates:
                    if g['outcome']=='fail':
                        g['outcome']='inconclusive'
                        g['reason']='unconfirmed_retry'
        if len(client.trace)==group['trace_start']: break
        if group['reason'] in ('transport','continuation_cycle') or str(group['reason']).startswith('http_'): break
    client.connection.close()
    return {'groups':groups,'trace':client.trace,'elapsed_s':time.perf_counter()-start,'requests':len(client.trace)}
