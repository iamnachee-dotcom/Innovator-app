"""End-to-end loopback studio smoke test. Spawns no outbound network calls."""
from __future__ import annotations
import json
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def _port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]

def smoke():
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t);port=_port()
        p=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',str(temp/'forge.db'),
                            '--output',str(temp/'out'),'serve','--port',str(port)],
                           cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
        base=f'http://127.0.0.1:{port}'
        def request(path,params=None,headers=None):
            data=urllib.parse.urlencode(params).encode() if params is not None else None
            req=urllib.request.Request(base+path,data=data,headers=headers or {},method='POST' if params is not None else 'GET')
            with urllib.request.urlopen(req,timeout=15) as resp:
                return resp.status,resp.read(),resp.headers
        try:
            for _ in range(100):
                try:
                    if request('/health')[0]==200:break
                except (urllib.error.URLError,ConnectionError):
                    time.sleep(0.05)
            else:raise AssertionError('Server not ready')
            status,body,_=request('/')
            text=body.decode()
            assert 'Start a new invention' in text
            token=re.search(r'name="token" value="([A-Za-z0-9_-]+)"',text).group(1)
            create={'uid':'00000000000000000000','token':token,'title':'Local creator automation','sector':'Web',
                    'problem':'Manual publishing preparation takes a lot of time, testing the task tracker first.'}
            try:request('/action/new',{**create,'token':'fake'})
            except urllib.error.HTTPError as e:assert e.code==400
            else:raise AssertionError('CSRF bypass')
            status,body,_=request('/action/new',create)
            assert status==200 and b'Idea saved locally' in body
            uid=re.search(rb'/action/approve"><input type="hidden" name="uid" value="([a-f0-9]{20})"',body).group(1).decode()
            status,body,_=request('/action/approve',{'uid':uid,'token':token})
            assert b'Approved for a bounded' in body
            status,body,_=request('/action/evidence',{'uid':uid,'token':token,'url':'https://github.com/microsoft/playwright',
                'note':'Alternative workflow tool to inspect','kind':'alternative'})
            assert b'Evidence source saved' in body
            status,body,_=request('/action/trial',{'uid':uid,'token':token,'metric':'task time',
                'baseline':'120','candidate':'90','unit':'seconds','direction':'lower'})
            assert b'25.00%' in body
            fields=json.dumps([{'key':'workflow','label':'Workflow name','type':'text'},
                               {'key':'duration','label':'Minutes','type':'number'}])
            status,body,_=request('/action/schema',{'uid':uid,'token':token,'fields':fields})
            assert b'Custom schema saved (2 fields)' in body
            status,body,_=request('/action/run',{'uid':uid,'token':token})
            assert b'Pipeline passed QA' in body,body[:300]
            for name in ('index.html','domain_app.html','pilot_site.html'):
                status,raw,_=request(f'/artifact/{uid}/{name}')
                assert status==200 and raw.startswith(b'<!doctype html')
            status,raw,headers=request(f'/export/{uid}')
            archive=temp/'out.zip';archive.write_bytes(raw)
            from frontier_forge.release_pack import verify_release_archive
            assert verify_release_archive(archive)['valid']
            assert headers.get_content_type()=='application/zip'
            status,code_bytes,code_headers=request(f'/code-export/{uid}')
            assert status==200 and code_headers.get_content_type()=='application/zip'
            code_archive=temp/'code.zip';code_archive.write_bytes(code_bytes)
            with ZipFile(code_archive) as code:
                assert 'forge_app.py' in code.namelist()
                assert 'tests/test_forge_app.py' in code.namelist()
                assert 'SOURCE_MANIFEST.json' in code.namelist()
                code_manifest=json.loads(code.read('SOURCE_MANIFEST.json'))
                import hashlib
                assert all(hashlib.sha256(code.read(name)).hexdigest()==digest for name,digest in code_manifest['files'].items())
            try:request(f'/code-export/{uid}/../unknown')
            except urllib.error.HTTPError as e:assert e.code in (400,404)
            else:raise AssertionError('Code export traversal accepted')
            try:request(f'/artifact/{uid}/../../.env')
            except urllib.error.HTTPError as e:assert e.code in (400,404)
            else:raise AssertionError('Traversal accepted')
            try:request('/',headers={'Host':'malicious.test'})
            except urllib.error.HTTPError as e:assert e.code==403
            else:raise AssertionError('Host poisoning accepted')
            with ZipFile(archive) as z:
                pack=json.loads(z.read('DISTRIBUTION_KIT.json'))
                report=json.loads(z.read('QA_REPORT.json'))
                assert pack['published'] is False
                assert report['result']=='pass'
                print(f'STUDIO HTTP PASS: create → approve → evidence → metric → schema → run → 3 apps → 2 verified ZIPs; {len(report["checks"])} QA checks')
                return {'uid':uid,'qa_checks':len(report['checks']),'archive_bytes':len(raw)}
        finally:
            p.terminate()
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.kill();p.wait()

if __name__=='__main__':smoke()
