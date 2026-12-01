"""Full local HTTP research round-trip and permission checks (no network)."""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError


class ChatResearchHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.db=str(Path(cls.tmp.name)/'data'/'forge.db')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); cls.port=sock.getsockname()[1]
        cls.base=f'http://127.0.0.1:{cls.port}'
        cls.process=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',cls.db,'serve','--port',str(cls.port)],
            cwd=str(Path(__file__).parents[1]),env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''},
            stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        for _ in range(100):
            try:
                with urlopen(cls.base+'/health',timeout=.25):break
            except (HTTPError,OSError):
                if cls.process.poll() is not None:raise AssertionError('Process exited')
                time.sleep(.05)
        else:raise AssertionError('Research HTTP server failed to start')
        cls.page=cls.get('/chat')[1]
        match=re.search(r'const csrf=("[^"]+");',cls.page)
        if not match:raise AssertionError('Missing CSRF token')
        cls.csrf=json.loads(match.group(1))

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        try:cls.process.communicate(timeout=5)
        except subprocess.TimeoutExpired:cls.process.kill();cls.process.communicate()
        cls.tmp.cleanup()

    @classmethod
    def get(cls,path):
        req=Request(cls.base+path,headers={'Host':f'127.0.0.1:{cls.port}'})
        try:
            with urlopen(req,timeout=3) as r:return r.status,r.read().decode()
        except HTTPError as e:return e.code,e.read().decode()

    @classmethod
    def post(cls,path,payload,token=None,origin=None):
        req=Request(cls.base+path,data=json.dumps(payload).encode(),method='POST',headers={
            'Content-Type':'application/json','X-CSRF-Token':cls.csrf if token is None else token,
            'Origin':cls.base if origin is None else origin})
        try:
            with urlopen(req,timeout=4) as r:return r.status,json.loads(r.read())
        except HTTPError as e:
            body=e.read().decode()
            try:return e.code,json.loads(body)
            except ValueError:return e.code,{'error':body}

    def test_page_and_offline_research_and_history(self):
        self.assertIn('id="research-form"',self.page)
        self.assertIn('Source: saved local research',self.page)
        status,res=self.post('/chat/research',{'session_id':'','query':'web accessibility','scope':'local'},token='bad')
        self.assertEqual(status,403)
        status,res=self.post('/chat/research',{'session_id':'','query':'web accessibility','scope':'local'})
        self.assertEqual(status,200)
        self.assertEqual(res['model_calls'],0)
        self.assertEqual(res['network_sources_requested'],[])
        self.assertEqual(res['status'],'local-only')
        self.assertTrue(re.fullmatch(r'[0-9a-f]{24}',res['session_id']))
        s,history=self.get('/chat/research/history?session_id='+res['session_id'])
        self.assertEqual(s,200)
        self.assertEqual(json.loads(history)['reports'][0]['report_id'],res['report_id'])
        other=self.post('/chat/research',{'session_id':'x'*24,'query':'accessible web','scope':'local'})
        self.assertEqual(other[0],400)
        bad_origin=self.post('/chat/research',{'session_id':'','query':'accessible web','scope':'local'},origin='https://hostile.invalid')
        self.assertEqual(bad_origin[0],403)
        self.assertEqual(self.post('/chat/research/promote',{'session_id':res['session_id'],'report_id':res['report_id'],'index':0})[0],400)
        self.assertEqual(self.post('/chat/delete',{'session_id':res['session_id']})[0],200)
        self.assertEqual(self.get('/chat/research/history?session_id='+res['session_id'])[0],400)

    def test_seed_dated_snapshot_explicitly_and_review_only(self):
        status,resp=self.post('/chat/research/load-snapshot',{})
        self.assertEqual(status,200)
        self.assertEqual(resp['fetched'],7)
        self.assertIn('not cryptographically',resp['note'])
        status,res=self.post('/chat/research',{'session_id':'','query':'playwright browser','scope':'local'})
        self.assertEqual(status,200)
        self.assertTrue(any('playwright' in f['title'].lower() for f in res['findings']))
        self.assertFalse(any(f['promotable'] for f in res['findings']))
        from frontier_forge.storage import Store
        with Store(self.db) as store:
            self.assertTrue(all(row['status']=='new' for row in store.list()))

    def test_payload_validation(self):
        for data in ({'session_id':'','query':'safe','scope':'all','unexpected':'x'},
                     {'session_id':'','query':'x','scope':'local'},
                     {'session_id':'','query':'valid','scope':'local','include_context':True}):
            self.assertEqual(self.post('/chat/research',data)[0],400)
        self.assertEqual(self.post('/chat/message',{'session_id':'','message':'hi','provider':'demo','include_research':'yes'})[0],400)

if __name__=='__main__':unittest.main()
