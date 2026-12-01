"""Actual localhost chat-to-build workflow; no outside network/provider calls."""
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
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class ChatApprovalHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.db=str(Path(cls.tmp.name)/'data'/'forge.db')
        cls.out=str(Path(cls.tmp.name)/'generated')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));cls.port=sock.getsockname()[1]
        cls.url=f'http://127.0.0.1:{cls.port}'
        cls.process=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',cls.db,'--output',cls.out,'serve','--port',str(cls.port)],
            cwd=str(Path(__file__).parents[1]),env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''},
            stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        for _ in range(100):
            try:
                with urlopen(cls.url+'/health',timeout=.25):break
            except (HTTPError,OSError):
                if cls.process.poll() is not None:raise AssertionError('Server process exited')
                time.sleep(.05)
        else:raise AssertionError('Server did not start')
        with urlopen(cls.url+'/chat',timeout=3) as res: cls.page=res.read().decode()
        token=re.search(r'const csrf=("[^"]+");',cls.page)
        if not token:raise AssertionError('CSRF token absent')
        cls.csrf=json.loads(token.group(1))

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        try:cls.process.communicate(timeout=5)
        except subprocess.TimeoutExpired:cls.process.kill();cls.process.communicate()
        cls.tmp.cleanup()

    def post(self,path,data,*,token=None,origin=None):
        req=Request(self.url+path,data=json.dumps(data).encode(),method='POST',headers={
            'Content-Type':'application/json','X-CSRF-Token':self.csrf if token is None else token,
            'Origin':self.url if origin is None else origin})
        try:
            with urlopen(req,timeout=15) as r: return r.status,json.loads(r.read())
        except HTTPError as err:
            body=err.read().decode()
            try:return err.code,json.loads(body)
            except ValueError:return err.code,{'error':body}

    def test_connected_offline_review_approve_build_export(self):
        self.assertIn('Review for local build',self.page)
        self.assertIn('Inspect GitHub source',self.page)
        self.assertEqual(self.post('/chat/research/load-snapshot',{})[0],200)
        _,report=self.post('/chat/research',{'session_id':'','query':'playwright browser','scope':'local'})
        self.assertGreater(len(report['findings']),0)
        pos=next(i for i,f in enumerate(report['findings']) if 'playwright' in f['title'].lower())
        data={'session_id':report['session_id'],'report_id':report['report_id'],'index':pos}
        self.assertEqual(self.post('/chat/source/inspect',data)[0],400) # saved record is not a freshly inspected GitHub repo
        self.assertEqual(self.post('/chat/action/review',data,token='bad')[0],403)
        self.assertEqual(self.post('/chat/action/review',data,origin='https://attacker.example')[0],403)
        status,review=self.post('/chat/action/review',data)
        self.assertEqual(status,200)
        self.assertEqual(review['status'],'new')
        self.assertEqual(review['model_calls'],0)
        key=review['review_token']
        payload={'session_id':report['session_id'],'review_token':key,'confirmed':True}
        self.assertEqual(self.post('/chat/action/build',payload)[0],400)
        self.assertEqual(self.post('/chat/action/approve',{**payload,'confirmed':False})[0],400)
        status,approval=self.post('/chat/action/approve',payload)
        self.assertEqual(status,200)
        self.assertEqual(approval['status'],'approved')
        self.assertEqual(self.post('/chat/action/approve',payload)[0],400)
        status,built=self.post('/chat/action/build',payload)
        self.assertEqual(status,200)
        self.assertEqual(built['qa']['result'],'pass')
        self.assertEqual(built['status'],'built')
        self.assertEqual(built['model_calls'],0)
        self.assertTrue((Path(self.out)/('experiment-'+built['uid'])/'code_project'/'forge_app.py').exists())
        with urlopen(self.url+'/export/'+built['uid'],timeout=4) as r:
            self.assertEqual(r.status,200)
            self.assertTrue(r.read(4).startswith(b'PK'))
        self.assertEqual(self.post('/chat/action/build',payload)[0],400)
        # The served preview must also fail closed if an already-built asset changes.
        artifact=Path(self.out)/('experiment-'+built['uid'])/'index.html'
        original=artifact.read_bytes()
        try:
            artifact.write_bytes(original+b'\n<!-- altered after QA -->\n')
            try:
                with urlopen(self.url+'/artifact/'+built['uid']+'/index.html',timeout=4):
                    self.fail('Tampered built preview must be rejected')
            except HTTPError as exc:
                self.assertEqual(exc.code,409)
        finally:
            artifact.write_bytes(original)

    def test_wrong_session_or_arbitrary_payload_cannot_trigger_build(self):
        _,report=self.post('/chat/research',{'session_id':'','query':'no match please','scope':'local'})
        self.assertEqual(self.post('/chat/action/review',{'session_id':report['session_id'],'report_id':report['report_id'],'index':800})[0],400)
        self.assertEqual(self.post('/chat/action/approve',{'session_id':report['session_id'],'review_token':'arbitrary','confirmed':True})[0],400)
        self.assertEqual(self.post('/chat/action/build',{'session_id':report['session_id'],'review_token':'arbitrary','confirmed':True})[0],400)
        self.assertEqual(self.post('/chat/action/build',{'session_id':report['session_id'],'review_token':'arbitrary','confirmed':True,'uid':'001'})[0],400)

if __name__=='__main__': unittest.main()
