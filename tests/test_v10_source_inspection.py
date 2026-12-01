import base64
import tempfile
import unittest
from pathlib import Path

from frontier_forge.chatbot import ChatStore, ChatError
from frontier_forge.storage import Store
from frontier_forge.research_tools import run_research
from frontier_forge.source_inspection import inspect_finding, InspectError


class SourceInspectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.db=str(Path(self.temp.name)/'app.db')
        self.chat=ChatStore(self.db); self.store=Store(self.db)
        self.sample=run_research(self.chat,self.store,session_id='',query='accessible web',scope='github',
            github_fetcher=lambda _: {'items':[{'full_name':'sample/assistive','html_url':'https://github.com/sample/assistive',
                                                'description':'Accessibility software'}]})
    def tearDown(self): self.chat.close();self.store.close();self.temp.cleanup()

    def test_inspects_canonical_repo_and_readme_with_source_citation(self):
        calls=[]
        def fake(url):
            calls.append(url)
            if url.endswith('/readme'):
                return {'encoding':'base64','content':base64.b64encode(b'# Project\nA public accessibility tool.').decode()}
            return {'full_name':'sample/assistive','html_url':'https://github.com/sample/assistive','archived':False,
                    'stargazers_count':84,'default_branch':'main','license':{'spdx_id':'MIT'},'pushed_at':'2026-11-29T10:00:00Z'}
        result=inspect_finding(self.chat,session_id=self.sample['session_id'],report_id=self.sample['report_id'],index=0,fetcher=fake)
        self.assertEqual(result['status'],'source-inspected')
        self.assertEqual(result['license_reported'],'MIT')
        self.assertIn('A public accessibility tool',result['readme_excerpt'])
        self.assertIn('github.com/sample/assistive',result['source_url'])
        self.assertTrue(result['readme_sha256'])
        self.assertEqual(len(calls),2)
        self.assertEqual(self.chat.inspection_get(self.sample['session_id'],self.sample['report_id'],0)['status'],'source-inspected')
        self.assertIn('not',result['limitations'][0].lower())

    def test_rejects_mismatched_repo_response_before_readme(self):
        calls=[]
        def bogus(url):
            calls.append(url);return {'full_name':'attacker/other','html_url':'https://github.com/attacker/other'}
        with self.assertRaises(InspectError):
            inspect_finding(self.chat,session_id=self.sample['session_id'],report_id=self.sample['report_id'],index=0,fetcher=bogus)
        self.assertEqual(len(calls),1)

    def test_readme_failure_remains_visible_not_fake_success(self):
        def partial(url):
            if url.endswith('/readme'):raise OSError('test network unavailable')
            return {'full_name':'sample/assistive','html_url':'https://github.com/sample/assistive','license':None}
        result=inspect_finding(self.chat,session_id=self.sample['session_id'],report_id=self.sample['report_id'],index=0,fetcher=partial)
        self.assertEqual(result['status'],'metadata-only')
        self.assertFalse(result['readme_sha256'])
        self.assertEqual(result['license_reported'],'unknown')
        self.assertIn('README',result['warnings'][0])

    def test_report_session_scope_and_delete_cascades_inspection(self):
        other=self.chat.new_session()
        with self.assertRaises(ChatError):
            inspect_finding(self.chat,session_id=other,report_id=self.sample['report_id'],index=0,fetcher=lambda _: {})
        self.chat.delete_session(self.sample['session_id'])
        with self.assertRaises(ChatError): self.chat.inspection_get(self.sample['session_id'],self.sample['report_id'],0)

    def test_local_saved_and_demo_source_not_silently_promoted_to_inspected(self):
        local=run_research(self.chat,self.store,session_id=self.sample['session_id'],query='nothing',scope='local')
        with self.assertRaises(InspectError): inspect_finding(self.chat,session_id=local['session_id'],report_id=local['report_id'],index=0,fetcher=lambda _: {})

if __name__=='__main__': unittest.main()
