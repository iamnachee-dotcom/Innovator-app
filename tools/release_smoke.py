"""Real localhost release acceptance; no provider calls or credentials used.

Verifies first-run settings, readiness, private backup, CSRF, advisory lock,
UI availability and offline restore using a temporary database.
"""
import json
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from frontier_forge.recovery import restore_backup, verify_backup, RecoveryError
from frontier_forge.chatbot import ChatStore


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]


def main():
    with tempfile.TemporaryDirectory() as t:
        directory=Path(t);db=directory/'data'/'forge.db';port=free_port()
        base=f'http://127.0.0.1:{port}'
        proc=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',str(db),'--output',str(directory/'out'),
                               'serve','--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        def call(path,payload=None,headers=None):
            data=json.dumps(payload).encode() if payload is not None else None
            req=urllib.request.Request(base+path,data=data,method='POST' if payload is not None else 'GET',
                 headers=({'Content-Type':'application/json',**(headers or {})} if payload is not None else (headers or {})))
            try:
                with urllib.request.urlopen(req,timeout=15) as result:
                    return result.status,result.read(),dict(result.headers)
            except urllib.error.HTTPError as e:
                return e.code,e.read(),dict(e.headers)
        try:
            for _ in range(100):
                try:
                    if call('/health')[0]==200:break
                except (OSError,urllib.error.URLError):time.sleep(.05)
            else:raise AssertionError('Studio did not become ready')
            status,html,_=call('/settings')
            assert status==200 and b'Download private data backup' in html
            token=re.search(rb'const csrf="([A-Za-z0-9_-]+)";',html).group(1).decode()
            status,raw,_=call('/readiness')
            assert status==200 and json.loads(raw)['database']['integrity_ok']
            key='DUMMY_NOT_A_REAL_GEMINI_KEY'
            status,raw,_=call('/settings/save',{'key':key,'model':'gemini-2.5-flash','remember':False},
                               headers={'X-CSRF-Token':token})
            assert status==200 and json.loads(raw)['gemini_configured']
            status,raw,_=call('/readiness')
            assert json.loads(raw)['gemini']['configured']
            assert key.encode() not in raw
            status,raw,_=call('/backup/create',{},headers={'X-CSRF-Token':'WRONG'})
            assert status==403
            status,data,headers=call('/backup/create',{},headers={'X-CSRF-Token':token})
            assert status==200 and headers['Content-Type']=='application/zip'
            assert key.encode() not in data
            backup=directory/'private-backup.zip';backup.write_bytes(data)
            verdict=verify_backup(backup)
            assert verdict['valid'],verdict
            try:
                restore_backup(backup,db,confirmed=True)
            except RecoveryError as e:
                assert 'using' in str(e).lower() or 'shut down' in str(e).lower()
            else:raise AssertionError('Restore was allowed while the app was running')
            assert call('/chat')[0]==200
        finally:
            proc.terminate()
            try:proc.wait(timeout=6)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        restore_backup(backup,db,confirmed=True)
        reopened=ChatStore(str(db))
        try:
            assert reopened.total_messages()==0
        finally:reopened.close()
        print('RELEASE HTTP PASS: readiness → session key (not disclosed) → CSRF backup check → ZIP verification → live restore refused → offline restore passed')

if __name__=='__main__':main()
