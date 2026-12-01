"""Acceptance-first checks: unreviewed code never runs on the host."""
import json
import tempfile
import unittest
from pathlib import Path

from frontier_forge.autonomous_invention import (
    validate_invention_brief, validate_candidate, run_invention,
    verify_invention_archive, InventionError,
)


class InventionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.brief = {'name':'Field Tracker', 'goal':'Keep a typed list of experiments',
                      'acceptance':['Create a record','Retrieve an existing record']}
        self.good = json.dumps({'files': {
            'src/__init__.py':'',
            'src/app.py':'def add(items, item):\n    items.append(item)\n    return items\n',
            'tests/__init__.py':'',
            'tests/test_app.py':'import unittest\nfrom src.app import add\nclass T(unittest.TestCase):\n def test_add(self):\n  self.assertEqual(add([], 4), [4])\n'}})

    def test_approval_gate_calls_nothing(self):
        calls=[]
        with self.assertRaises(PermissionError):
            run_invention(self.brief,self.root,confirmed=False,generator=lambda p,c: calls.append(p),runner=lambda p: calls.append(p))
        self.assertEqual(calls,[])

    def test_rejects_invalid_brief_and_oversized_inputs(self):
        for bad in ({'name':'x','goal':'a','acceptance':[]},
                    {'name':'X','goal':'Small', 'acceptance':['do']},
                    {'name':'X'*200,'goal':'make a tool','acceptance':['do it']},
                    {'name':'Tracker','goal':'a'*3001,'acceptance':['do it']}):
            with self.assertRaises(InventionError): validate_invention_brief(bad)

    def test_rejects_path_traversal_unapproved_locations_and_no_tests(self):
        for files in ({'../escape.py':'print(3)','tests/test_x.py':'x'},
                      {'src/app.py':'print(1)'},
                      {'src/app.py':'print(1)','tests/test_owner_acceptance.py':'assert 1'},
                      {'src/app.py':'print(1)','tests/test_x.py':'x','Dockerfile':'FROM bad'},
                      {'src/.env':'secret','tests/test_x.py':'x'}):
            with self.assertRaises(InventionError):validate_candidate({'files':files})

    def test_rejects_invalid_syntax_and_excess_files(self):
        with self.assertRaises(InventionError):validate_candidate(json.loads(self.good.replace('return items','return ((((')))
        item=json.loads(self.good);item['files']['src/app.py']='x'*30000
        with self.assertRaises(InventionError):validate_candidate(item)

    def test_bounded_repair_and_verified_archive(self):
        failed={'result':'fail','mode':'container','exit_code':1,'output':'AssertionError: expected 3'}
        passed={'result':'pass','mode':'container','exit_code':0,'output':'ok'}
        outputs=[failed,passed]
        prompts=[]
        def model(prompt,config):
            prompts.append(prompt)
            return {'text':self.good, 'usage':{'total_tokens':100}}
        outcome=run_invention(self.brief,self.root,confirmed=True,generator=model,
                              runner=lambda path:outputs.pop(0),max_repairs=1)
        self.assertEqual(outcome['status'],'tests-passed')
        self.assertEqual(outcome['model_calls'],2)
        self.assertEqual(len(prompts),2)
        self.assertIn('AssertionError',prompts[1])
        self.assertEqual(outcome['provider_reported_tokens'],200)
        self.assertTrue(verify_invention_archive(outcome['archive'])['valid'])
        self.assertEqual(outcome['independent_acceptance'],'not-verified')

    def test_missing_sandbox_stops_without_verified_zip(self):
        from frontier_forge.sandbox import SandboxUnavailable
        result=run_invention(self.brief,self.root,confirmed=True,
                 generator=lambda p,c:{'text':self.good},
                 runner=lambda p: (_ for _ in ()).throw(SandboxUnavailable('no Docker')))
        self.assertEqual(result['status'],'needs-sandbox')
        self.assertIsNone(result['archive'])

    def test_failed_tests_never_export_although_repair_budget_exhausted(self):
        result=run_invention(self.brief,self.root,confirmed=True,
                             generator=lambda p,c:{'text':self.good},
                             runner=lambda p:{'mode':'container','result':'fail','output':'no','exit_code':1},max_repairs=1)
        self.assertEqual(result['status'],'tests-failed')
        self.assertEqual(result['model_calls'],2)
        self.assertIsNone(result['archive'])

    def test_noncontainer_fake_success_cannot_qualify(self):
        result=run_invention(self.brief,self.root,confirmed=True,
                             generator=lambda p,c:{'text':self.good},
                             runner=lambda p:{'mode':'host','result':'pass','exit_code':0},max_repairs=0)
        self.assertEqual(result['status'],'needs-sandbox')
        self.assertIsNone(result['archive'])

    def test_verified_archive_tampering_detected(self):
        outcome=run_invention(self.brief,self.root,confirmed=True,
                    generator=lambda p,c:{'text':self.good},
                    runner=lambda p:{'result':'pass','mode':'container','exit_code':0},max_repairs=0)
        import zipfile
        archive=outcome['archive']
        with zipfile.ZipFile(archive,'a') as z:z.writestr('new.py','print(123)')
        self.assertFalse(verify_invention_archive(archive)['valid'])

    def test_owner_acceptance_is_injected_unchanged_and_counted(self):
        test='import unittest\nclass Owner(unittest.TestCase):\n def test_truth(self): self.assertTrue(True)\n'
        result=run_invention(self.brief,self.root,confirmed=True,owner_acceptance=test,
                   generator=lambda p,c:{'text':self.good},
                   runner=lambda p:{'result':'pass','mode':'container','exit_code':0},max_repairs=0)
        self.assertEqual(result['independent_acceptance'],'owner-supplied-tests-passed-in-container')
        fp=Path(result['workspace'])/'tests'/'test_owner_acceptance.py'
        self.assertEqual(fp.read_text(),test)
        self.assertTrue(verify_invention_archive(result['archive'])['valid'])

class PreflightTests(unittest.TestCase):
    def test_container_unavailable_prevents_network_cost(self):
        from unittest.mock import patch
        from frontier_forge.autonomous_invention import run_invention
        calls=[]
        brief={'name':'Sample tracking tool','goal':'Track records in a simple application',
               'acceptance':['Add a record']}
        with tempfile.TemporaryDirectory() as folder:
            with patch('frontier_forge.autonomous_invention.sandbox_preflight',return_value={'ready':False,'reason':'no Docker'}):
                result=run_invention(brief,folder,confirmed=True,generator=lambda p,c:calls.append(p))
        self.assertEqual(result['status'],'needs-sandbox')
        self.assertEqual(result['model_calls'],0)
        self.assertEqual(calls,[])

class ProviderBoundaryTests(unittest.TestCase):
    def test_gemini_code_request_uses_secret_header_and_bounded_output(self):
        from unittest.mock import patch
        from frontier_forge.autonomous_invention import gemini_code_generate
        reqs=[]
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self,n):
                data={'candidates':[{'content':{'parts':[{'text':'{"files":{}}'}]}}],
                      'usageMetadata':{'totalTokenCount':137}}
                return json.dumps(data).encode()
        def fake(req,timeout):reqs.append((req,timeout));return Response()
        secret='DUMMY_KEY_NOT_REAL_123'
        with patch('frontier_forge.autonomous_invention.urlopen',fake):
            response=gemini_code_generate('Build small local app',{'GEMINI_API_KEY':secret,'GEMINI_MODEL':'gemini-2.5-flash'})
        self.assertEqual(response['usage']['total_tokens'],137)
        self.assertEqual(len(reqs),1)
        req,timeout=reqs[0]
        self.assertNotIn(secret,req.full_url)
        self.assertEqual(req.get_header('X-goog-api-key'),secret)
        body=json.loads(req.data)
        self.assertLessEqual(body['generationConfig']['maxOutputTokens'],4096)
        self.assertEqual(body['generationConfig']['responseMimeType'],'application/json')

    def test_model_key_or_transport_failure_does_not_echo_secret(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        from frontier_forge.autonomous_invention import gemini_code_generate
        secret='DUMMY_KEY_NOT_REAL_123'
        def denied(*a,**k):raise HTTPError('https://example.test',429,secret,{},None)
        with patch('frontier_forge.autonomous_invention.urlopen',denied):
            with self.assertRaises(InventionError) as e:
                gemini_code_generate('Build app',{'GEMINI_API_KEY':secret,'GEMINI_MODEL':'gemini-2.5-flash'})
        self.assertNotIn(secret,str(e.exception))
        self.assertIn('quota',str(e.exception).lower())

if __name__=="__main__": unittest.main()
