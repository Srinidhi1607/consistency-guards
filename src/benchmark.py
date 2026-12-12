"""SQLite pagination subject and deterministic controller; never imported by checker."""
import json
import random
import sqlite3
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socket
from threading import Thread
from urllib.parse import urlparse, parse_qs


class Controller:
    def reset(self, seed=0, n=37, engine='offset', mode='version', schedule='none', fault='correct', freeze=False):
        if hasattr(self, 'db'):
            self.db.close()
        self.db = sqlite3.connect(':memory:', check_same_thread=False)
        self.db.execute('create table records(id integer primary key, score integer)')
        rng = random.Random(seed)
        self.initial = [{'id': i+1, 'score': rng.randrange(max(1, n//3))} for i in range(n)]
        self.state = deepcopy(self.initial)
        self.db.executemany('insert into records values(:id,:score)', self.state)
        self.engine, self.mode, self.schedule, self.fault = engine, mode, schedule, fault
        self.freeze = freeze
        self.version = 0
        self.page_count = 0
        self.views = {}
        self.events = []
        self.audit = []
        self.target = rng.choice(self.state)['id'] if self.state else None

    def mutate(self, op):
        if op == 'insert':
            row = {'id': 100000+self.version, 'score': -10-self.version}
            self.state.append(row)
            self.db.execute('insert into records values(:id,:score)', row)
        elif op == 'delete':
            target = min(self.state, key=lambda r:(r['score'],r['id']))['id'] if self.state else None
            self.state = [r for r in self.state if r['id'] != target]
            self.db.execute('delete from records where id=?', (target,))
        elif op == 'move':
            for r in self.state:
                if r['id'] == self.target:
                    r['score'] = -100-self.version
            self.db.execute('update records set score=? where id=?', (-100-self.version,self.target))
        self.db.commit()
        self.version += 1
        self.events.append({'after_page':self.page_count, 'op':op, 'version':self.version, 'state':deepcopy(self.state)})

    def after_page(self):
        self.page_count += 1
        if self.freeze:
            return
        if self.page_count == 1:
            if self.schedule == 'burst': self.mutate('insert')
            if self.schedule == 'delete': self.mutate('delete')
            if self.schedule == 'move': self.mutate('move')
            if self.schedule == 'aba':
                self.mutate('insert')
                self.mutate('delete')
        if self.schedule == 'churn' and self.page_count % 2 == 1:
            self.mutate('insert' if self.page_count % 4 == 1 else 'delete')

    def dispatch(self, method, path, q):
        if path == '/version':
            return 200, {'version':self.version if self.mode != 'unknown' else None}
        if path == '/snapshots' and method == 'POST':
            token = str(len(self.views)+1)
            self.views[token] = {'version':self.version, 'state':deepcopy(self.state)}
            self.db.execute(f'create table view_{token} as select * from records')
            return 201, {'snapshot':token, 'version':self.version}
        if path != '/records': return 404, {'error':'not found'}
        size = int(q.get('size', 5))
        if size not in (1,2,5,11): return 400, {'error':'unsupported page size'}
        token = q.get('snapshot')
        if token and token not in self.views: return 410, {'error':'expired snapshot'}
        cursor = json.loads(q['cursor']) if 'cursor' in q else None
        expected_state = deepcopy(self.views[token]['state'] if token else self.state)
        expected_version = self.views[token]['version'] if token else self.version
        table = f'view_{token}' if token else 'records'
        if token and self.fault in ('snapshot_leak','snapshot_lie'): table = 'records'
        clauses = []
        args = []
        if self.fault == 'common_omit': clauses.append('id != 5')
        offset = int(cursor) if cursor is not None and self.engine == 'offset' else 0
        if self.engine == 'keyset' and cursor is not None:
            score, ident = cursor
            op = '>=' if self.fault == 'repeat' else '>'
            clauses.append(f'(score,id) {op} (?,?)')
            args.extend([score,ident])
        if self.engine == 'offset' and cursor is not None:
            if self.fault == 'skip': offset += 1
            if self.fault == 'repeat': offset = max(0, offset-1)
        sql = f'select id,score from {table}'
        if clauses: sql += ' where ' + ' and '.join(clauses)
        sql += ' order by score,id limit ? offset ?'
        # A keyset skip is independently located after the continuation predicate.
        shift = 1 if self.engine == 'keyset' and cursor is not None and self.fault == 'skip' else 0
        rows = self.db.execute(sql, args+[size+1, offset if self.engine == 'offset' else shift]).fetchall()
        items = [{'id':i,'score':s} for i,s in rows[:size]]
        has_more = len(rows) > size
        nxt = None
        if has_more and items:
            nxt = offset+size if self.engine == 'offset' else [items[-1]['score'],items[-1]['id']]
        if self.fault == 'truncate' and size == 5: nxt = None
        shown_version = expected_version
        if token and self.fault == 'snapshot_leak': shown_version = self.version
        response = {'items':items,'next':nxt,'version':shown_version if self.mode != 'unknown' else None,'snapshot':token}
        self.audit.append({'query':deepcopy(q), 'expected_state':expected_state,'expected_version':expected_version,
                           'response':deepcopy(response),'live_version':self.version,'page_index':self.page_count})
        self.after_page()
        return 200, response


class Server:
    def __init__(self):
        self.controller = Controller()
        self.controller.reset()
        controller = self.controller
        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def setup(self):
                super().setup()
                self.connection.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            def log_message(self, *args): pass
            def do_GET(self): self.handle_request()
            def do_POST(self): self.handle_request()
            def handle_request(self):
                parsed = urlparse(self.path)
                q = {k:v[0] for k,v in parse_qs(parsed.query).items()}
                try: status, body = controller.dispatch(self.command,parsed.path,q)
                except (ValueError,TypeError,sqlite3.Error) as e: status,body = 400,{'error':str(e)}
                data = json.dumps(body,separators=(',',':')).encode()
                self.send_response(status)
                self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        self.http = ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread = Thread(target=self.http.serve_forever,daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.http.server_port}'
    def close(self):
        self.http.shutdown()
        self.http.server_close()
        self.thread.join()
        self.controller.db.close()

if __name__ == '__main__':
    import time
    s=Server()
    print(s.url,flush=True)
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt: s.close()
