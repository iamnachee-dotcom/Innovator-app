"""Cross-process local UI checks, no Gemini traffic or execution of generated code."""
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


class InventionHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tempfile.TemporaryDirectory()
        cls.db=str(Path(cls.t.name)/'forge.db')
        cls.out=str(Path(cls.t.name)/'output')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));cls.port=sock.getsockname()[1]
        cls.url=f'http://127.0.0.1:{cls.port}'
        cls.process=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',cls.db,'--output',cls.out,
                                      'serve','--port',str(cls.port)],
                   cwd=str(Path(__file__).parents[1]),env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''},
                   stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        for _ in range(100):
            try:
                with urlopen(cls.url+'/health',timeout=.25):break
            except (HTTPError,OSError):
                if cls.process.poll() is not None:raise AssertionError('Server crashed')
                time.sleep(.05)
        else:raise AssertionError('Server failed to start')
        with urlopen(cls.url+'/invent',timeout=4) as res:
            cls.html=res.read().decode()
        match=re.search(r'const token=("[^"\n]+")',cls.html)
        if not match:raise AssertionError('CSRF token not found')
        cls.csrf=json.loads(match.group(1))

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        try:cls.process.communicate(timeout=5)
        except subprocess.TimeoutExpired:cls.process.kill();cls.process.communicate()
        cls.t.cleanup()

    def post(self,obj,*,csrf=None):
        r=Request(self.url+'/invent/run',data=json.dumps(obj).encode(),method='POST',headers={
            'Content-Type':'application/json','X-CSRF-Token':self.csrf if csrf is None else csrf,
            'Origin':self.url})
        try:
            with urlopen(r,timeout=7) as res:return res.status,json.loads(res.read())
        except HTTPError as e:return e.code,json.loads(e.read())

    def test_page_and_no_key_containers_deny_without_network(self):
        self.assertIn('Invention Lab',self.html)
        self.assertIn('Gemini Settings',self.html)
        self.assertIn('Setup incomplete',self.html)
        self.assertIn('Docker',self.html)
        brief={'name':'Task management tool','goal':'Track active tasks and outcomes for a small team',
               'acceptance':['Create one task','List my saved tasks'],'confirmed':True,'max_repairs':0}
        status,out=self.post(brief)
        self.assertEqual(status,503)
        self.assertEqual(out['status'],'needs-sandbox')
        self.assertEqual(out['model_calls'],0)
        self.assertFalse(out.get('download_path'))
        self.assertEqual(self.post(brief,csrf='bad')[0],403)
        self.assertEqual(self.post({**brief,'confirmed':False})[0],403)
        self.assertEqual(self.post({**brief,'extra':'surprise'})[0],400)
        self.assertEqual(self.post({**brief,'max_repairs':999})[0],400)
        with self.assertRaises(HTTPError) as req:
            urlopen(self.url+'/invent/download/'+'1'*16,timeout=3)
        self.assertEqual(req.exception.code,404)

    def test_only_approved_opportunity_prefills_lab(self):
        from frontier_forge.storage import Store
        from frontier_forge.invention import create_idea
        from frontier_forge.agents import OpportunityAgent
        store=Store(self.db)
        idea=create_idea('Public info tracker','Web','Organize publication records and show sources')
        try:
            store.upsert(OpportunityAgent().run(idea))
            with urlopen(self.url+'/invent?uid='+idea.uid,timeout=4) as r:
                html=r.read().decode()
            self.assertNotIn('value="Public info tracker"',html)
            store.update_status(idea.uid,'approved')
            with urlopen(self.url+'/invent?uid='+idea.uid,timeout=4) as r:
                html=r.read().decode()
            self.assertIn('value="Public info tracker"',html)
            self.assertIn('Organize publication records',html)
            self.assertIn('const linkedUid="'+idea.uid+'"',html)
            payload={'name':'Public info tracker','goal':'Organize publication records and show sources',
                'acceptance':['Track one source'],'confirmed':True,'max_repairs':0,'uid':idea.uid}
            self.assertEqual(self.post(payload)[0],503)
            self.assertEqual(self.post({**payload,'name':'Unexpected change'})[0],403)
            store.update_status(idea.uid,'rejected')
            self.assertEqual(self.post(payload)[0],403)
        finally:store.close()

    def test_old_pages_still_reachable(self):
        with urlopen(self.url+'/chat',timeout=3) as r:self.assertIn('Frontier Forge',r.read().decode())
        with urlopen(self.url+'/',timeout=3) as r:self.assertIn('Invention Lab',r.read().decode())

if __name__=='__main__':unittest.main()
