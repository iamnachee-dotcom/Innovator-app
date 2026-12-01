"""Real localhost chat workflow; no outbound API calls or credentials."""
from __future__ import annotations
import json, re, socket, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]

def smoke():
    with tempfile.TemporaryDirectory() as tmp:
        port=free_port();base=f'http://127.0.0.1:{port}'
        proc=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',str(Path(tmp)/'forge.db'),'serve','--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        def call(path,body=None,headers=None):
            data=json.dumps(body).encode() if body is not None else None
            req=urllib.request.Request(base+path,data=data,method='POST' if body is not None else 'GET',headers=headers or {})
            try:
                with urllib.request.urlopen(req,timeout=9) as r:return r.status,r.read().decode(),dict(r.headers)
            except urllib.error.HTTPError as e:return e.code,e.read().decode(),dict(e.headers)
        try:
            for _ in range(100):
                try:
                    if call('/health')[0]==200:break
                except (OSError,urllib.error.URLError):time.sleep(.04)
            else:raise AssertionError('Server did not become ready')
            code,html,_=call('/chat')
            assert code==200 and 'Chat with Frontier Forge' in html,(code,html[:150])
            token=re.search(r'const csrf="([A-Za-z0-9_-]+)";',html).group(1)
            status,raw,_=call('/chat/status')
            assert status==200 and json.loads(raw)['gemini_configured'] is False
            payload={'session_id':'','message':'Hello','provider':'demo','include_context':False}
            status,raw,_=call('/chat/message',payload,headers={'Content-Type':'application/json','X-CSRF-Token':'invalid'})
            assert status==403,(status,raw)
            status,raw,_=call('/chat/message',payload,headers={'Content-Type':'application/json','X-CSRF-Token':token,'Origin':'http://example.com'})
            assert status==403,(status,raw)
            status,raw,_=call('/chat/message',payload,headers={'Content-Type':'application/json','X-CSRF-Token':token})
            assert status==200,(status,raw)
            first=json.loads(raw);assert first['demo'] and 'scripted' in first['answer'].lower()
            payload.update(session_id=first['session_id'],message='Show projects')
            status,raw,_=call('/chat/message',payload,headers={'Content-Type':'application/json','X-CSRF-Token':token})
            assert status==200,(status,raw)
            second=json.loads(raw);assert second['session_id']==first['session_id']
            status,raw,_=call('/chat/history?session_id='+first['session_id'])
            assert status==200 and len(json.loads(raw)['messages'])==4
            bad={**payload,'provider':'gemini'}
            status,raw,_=call('/chat/message',bad,headers={'Content-Type':'application/json','X-CSRF-Token':token})
            assert status==503 and 'not configured' in json.loads(raw)['error'].lower()
            status,raw,_=call('/chat/history?session_id='+first['session_id'])
            assert len(json.loads(raw)['messages'])==4,'Failed Gemini request changed history'
            status,raw,_=call('/chat/delete',{'session_id':first['session_id']},headers={'Content-Type':'application/json','X-CSRF-Token':'wrong'})
            assert status==403
            status,raw,_=call('/chat/delete',{'session_id':first['session_id']},headers={'Content-Type':'application/json','X-CSRF-Token':token})
            assert status==200 and json.loads(raw)['deleted'] is True
            status,raw,_=call('/chat/history?session_id='+first['session_id'])
            assert status==400, 'Deleted transcript could still be read'
            status,raw,_=call('/chat/history?session_id=../etc/passwd')
            assert status==400
            status,raw,_=call('/chat',headers={'Host':'evil.test'})
            assert status==403
            print('CHAT HTTP PASS: GET page → CSRF denial → Origin denial → 2 persisted turns → failed Gemini no fallback → history unchanged → session deleted → traversal/host denied')
            return True
        finally:
            proc.terminate()
            try:proc.wait(timeout=4)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()

if __name__=='__main__':smoke()
