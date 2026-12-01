import tempfile
import unittest
from pathlib import Path

from frontier_forge.chatbot import ChatStore, ChatError
from frontier_forge.storage import Store
from frontier_forge.research_tools import run_research, promote_finding
from frontier_forge.chat_actions import review_opportunity, approve_opportunity, build_opportunity, ActionError

class ChatActionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/'forge.db')
        self.chat=ChatStore(self.db); self.store=Store(self.db);self.out=Path(self.tmp.name)/'builds'
        self.result=run_research(self.chat,self.store,session_id='',query='research agent',scope='github',github_fetcher=lambda _: {
            'items':[{'full_name':'test-lab/agent','html_url':'https://github.com/test-lab/agent','description':'Open agent software'}]})
        self.sid=self.result['session_id'];self.rid=self.result['report_id']
        self.record=promote_finding(self.chat,self.store,session_id=self.sid,report_id=self.rid,index=0)
    def tearDown(self):self.chat.close();self.store.close();self.tmp.cleanup()

    def test_review_is_read_only_with_explicit_warnings(self):
        plan=review_opportunity(self.chat,self.store,session_id=self.sid,report_id=self.rid,index=0)
        self.assertEqual(plan['uid'],self.record['uid'])
        self.assertEqual(plan['status'],'new')
        self.assertEqual(self.store.get(self.record['uid'])['status'],'new')
        self.assertFalse(self.store.runs(self.record['uid']))
        self.assertTrue(plan['review_token'])
        self.assertIn('unverified',str(plan['limitations']).lower())
        self.assertEqual(plan['model_calls'],0)

    def test_build_denied_without_explicit_approval_and_confirm(self):
        plan=review_opportunity(self.chat,self.store,session_id=self.sid,report_id=self.rid,index=0)
        with self.assertRaises((ActionError,PermissionError)):
            build_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=True,output_dir=self.out)
        with self.assertRaises(ActionError):
            approve_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=False)
        self.assertEqual(self.store.get(self.record['uid'])['status'],'new')

    def test_human_two_stage_approval_then_working_build(self):
        plan=review_opportunity(self.chat,self.store,session_id=self.sid,report_id=self.rid,index=0)
        approved=approve_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=True)
        self.assertEqual(approved['status'],'approved')
        with self.assertRaises(ActionError):
            approve_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=True)
        with self.assertRaises(ActionError):
            build_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=False,output_dir=self.out)
        result=build_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=True,output_dir=self.out)
        self.assertEqual(result['status'],'built')
        self.assertEqual(result['qa']['result'],'pass')
        self.assertTrue((self.out/f"experiment-{self.record['uid']}"/'code_project'/'forge_app.py').exists())
        self.assertEqual(len(self.store.runs(self.record['uid'])),1)
        self.assertEqual(result['model_calls'],0)

    def test_review_token_scoped_to_chat_and_one_stale_review_cannot_approve(self):
        plan=review_opportunity(self.chat,self.store,session_id=self.sid,report_id=self.rid,index=0)
        other=self.chat.new_session()
        with self.assertRaises(ActionError):
            approve_opportunity(self.chat,self.store,session_id=other,review_token=plan['review_token'],confirmed=True)
        self.store.update_status(self.record['uid'],'rejected')
        with self.assertRaises(ActionError):
            approve_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=True)

    def test_arbitrary_uid_and_demo_cannot_be_used_as_implicit_authorization(self):
        with self.assertRaises((ChatError,ActionError)):
            review_opportunity(self.chat,self.store,session_id=self.chat.new_session(),report_id=self.rid,index=0)
        with self.assertRaises(ActionError):
            review_opportunity(self.chat,self.store,session_id=self.sid,report_id=self.rid,index=99)

    def test_review_tokens_removed_with_chat_and_expiry_enforced(self):
        plan=review_opportunity(self.chat,self.store,session_id=self.sid,report_id=self.rid,index=0)
        self.chat.connection.execute('UPDATE chat_action_reviews SET expires_at=0 WHERE token=?',(plan['review_token'],))
        self.chat.connection.commit()
        with self.assertRaises(ActionError):
            approve_opportunity(self.chat,self.store,session_id=self.sid,review_token=plan['review_token'],confirmed=True)
        self.chat.delete_session(self.sid)
        self.assertEqual(self.chat.connection.execute('SELECT count(*) FROM chat_action_reviews').fetchone()[0],0)

if __name__=='__main__':unittest.main()
