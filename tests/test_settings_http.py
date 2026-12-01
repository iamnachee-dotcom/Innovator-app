"""Integration expectations for easy Gemini setup via the actual local HTTP app."""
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
from urllib.request import Request,urlopen
from urllib.error import HTTPError


class SettingsHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.db=str(Path(cls.tmp.name)/'data'/'forge.db')
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));cls.port=s.getsockname()[1]
        cls.base=f'http://127.0.0.1:{cls.port}'
        env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''}
        cls.proc=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',cls.db,'serve','--port',str(cls.port)],
                            cwd=str(Path(__file__).parents[1]),env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        for _ in range(100):
            try:
                with urlopen(cls.base+'/health',timeout=.2): break
            except (OSError,HTTPError):
                if cls.proc.poll() is not None: raise AssertionError('Server exited before startup')
                time.sleep(.05)
        else: raise AssertionError('Server never started')

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        try: cls.proc.communicate(timeout=5)
        except subprocess.TimeoutExpired: cls.proc.kill();cls.proc.communicate()
        cls.tmp.cleanup()

    def get(self,path):
        with urlopen(self.base+path,timeout=3) as resp:
            return resp.status,resp.read().decode()

    def post(self,path,obj,csrf,headers=None):
        req=Request(self.base+path,method='POST',data=json.dumps(obj).encode(),headers={
            'Content-Type':'application/json','X-CSRF-Token':csrf,'Origin':self.base,**(headers or {})})
        try:
            with urlopen(req,timeout=3) as r:return r.status,json.loads(r.read())
        except HTTPError as e:
            return e.code,json.loads(e.read())

    def test_setup_save_reopen_remove_and_security(self):
        status,page=self.get('/settings');self.assertEqual(status,200)
        self.assertIn('Connect Gemini',page)
        match=re.search(r'const csrf=("[^"]+");',page)
        self.assertIsNotNone(match)
        csrf=json.loads(match.group(1)); key='MockGeminiValueForHttpTests12345'
        code,payload=self.post('/settings/save',{'key':key,'model':'gemini-2.5-flash','remember':True},csrf)
        self.assertEqual(code,200)
        self.assertTrue(payload['gemini_configured'])
        self.assertNotIn(key,json.dumps(payload))
        code,chat=self.get('/chat');self.assertEqual(code,200)
        self.assertIn('Gemini live AI',chat)
        self.assertIn('href="/settings"',chat)
        code,statusbody=self.get('/chat/status')
        self.assertTrue(json.loads(statusbody)['gemini_configured'])
        self.assertNotIn(key,statusbody)
        self.assertNotIn(key,self.get('/settings')[1])
        bad,data=self.post('/settings/remove',{},'bad-token')
        self.assertEqual(bad,403)
        bad_request=Request(self.base+'/settings/remove',method='POST',data=b'{}',headers={'Content-Type':'application/json','X-CSRF-Token':csrf,'Origin':'https://bad.invalid'})
        with self.assertRaises(HTTPError) as caught: urlopen(bad_request,timeout=3)
        self.assertEqual(caught.exception.code,403)
        code,removed=self.post('/settings/remove',{},csrf)
        self.assertEqual(code,200)
        self.assertFalse(removed['gemini_configured'])
        self.assertFalse(Path(self.db).parent.joinpath('.gemini-local.json').exists())

if __name__=='__main__':unittest.main()
