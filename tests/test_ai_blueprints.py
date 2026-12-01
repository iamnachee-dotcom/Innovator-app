"""Model assists with a data-only product blueprint, never runnable code."""
import json
import tempfile
import unittest
from pathlib import Path
from frontier_forge.storage import Store
from frontier_forge.chatbot import ChatStore
from frontier_forge.invention import create_idea, get_custom_blueprint
from frontier_forge.agents import OpportunityAgent
from frontier_forge.research_tools import run_research
from frontier_forge.chat_actions import review_opportunity, approve_opportunity

class Response:
    def __init__(self,payload):self.data=json.dumps(payload).encode()
    def __enter__(self):return self
    def __exit__(self,*a):return False
    def read(self,n):return self.data

class BlueprintFlow(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        db=str(Path(self.temp.name)/'forge.db')
        self.store=Store(db);self.chat=ChatStore(db)
        self.addCleanup(self.store.close);self.addCleanup(self.chat.close)
        item=create_idea('Publisher tracker','Web','Build a simple local content publishing checklist tracker.')
        self.store.upsert(OpportunityAgent().run(item));self.uid=item.uid
        report=run_research(self.chat,self.store,session_id='',query='Publisher tracker')
        self.session=report['session_id']
        review=review_opportunity(self.chat,self.store,session_id=self.session,report_id=report['report_id'],index=0)
        self.token=review['review_token']
        self.env={'GEMINI_API_KEY':'TEST_KEY_NOT_REAL','GEMINI_MODEL':'gemini-2.5-flash'}
        self.fields=[{'key':'content_title','label':'Content title','type':'text','required':True},
                     {'key':'posted_at','label':'Publishing date','type':'date','required':False}]

    def transport(self,body):
        def call(*args,**kwargs):
            return Response({'candidates':[{'content':{'parts':[{'text':body}]}}],
                             'usageMetadata':{'promptTokenCount':80,'candidatesTokenCount':65,'totalTokenCount':145}})
        return call

    def test_approval_and_separate_apply_are_required(self):
        from frontier_forge.ai_blueprints import propose_chat_blueprint,apply_chat_blueprint,BlueprintError
        with self.assertRaises(BlueprintError):
            propose_chat_blueprint(self.chat,self.store,session_id=self.session,review_token=self.token,
                                   confirmed=True,env=self.env,transport=self.transport(json.dumps({'fields':self.fields})))
        approve_opportunity(self.chat,self.store,session_id=self.session,review_token=self.token,confirmed=True)
        with self.assertRaises(BlueprintError):
            propose_chat_blueprint(self.chat,self.store,session_id=self.session,review_token=self.token,
                                   confirmed=False,env=self.env,transport=self.transport(json.dumps({'fields':self.fields})))
        proposal=propose_chat_blueprint(self.chat,self.store,session_id=self.session,review_token=self.token,
                                       confirmed=True,env=self.env,transport=self.transport(json.dumps({'fields':self.fields})))
        self.assertEqual(proposal['fields'],self.fields)
        self.assertEqual(proposal['model_calls'],1)
        self.assertEqual(self.chat.usage_summary(self.session)['total_tokens'],145)
        self.assertIsNone(get_custom_blueprint(self.store,self.uid))
        with self.assertRaises(BlueprintError):
            apply_chat_blueprint(self.chat,self.store,session_id=self.session,proposal_id=proposal['proposal_id'],confirmed=False)
        result=apply_chat_blueprint(self.chat,self.store,session_id=self.session,
                                    proposal_id=proposal['proposal_id'],confirmed=True)
        self.assertEqual(result['status'],'schema-applied')
        self.assertEqual(get_custom_blueprint(self.store,self.uid)['fields'],self.fields)
        from frontier_forge.orchestrator import run_pipeline
        destination=Path(self.temp.name)/'products'
        build=run_pipeline(self.store,self.uid,destination,ai=False,live=False)
        self.assertEqual(build['qa']['result'],'pass')
        specification=json.loads((destination/f'experiment-{self.uid}'/'code_project'/'app_spec.json').read_text())
        self.assertEqual(specification['fields'],self.fields)
        with self.assertRaises(BlueprintError):
            apply_chat_blueprint(self.chat,self.store,session_id=self.session,proposal_id=proposal['proposal_id'],confirmed=True)

    def test_malicious_or_invalid_model_schema_rejected(self):
        from frontier_forge.ai_blueprints import propose_chat_blueprint,BlueprintError
        approve_opportunity(self.chat,self.store,session_id=self.session,review_token=self.token,confirmed=True)
        for payload in ('Not JSON',json.dumps({'fields':[{'key':'<script>', 'label':'bad','type':'text'}]*2}),
                        json.dumps({'fields':self.fields,'command':'rm -rf /'}),
                        json.dumps({'fields':[{'key':'x','label':'X','type':'text','required':'yes'},
                                               {'key':'y','label':'Y','type':'text'}]})):
            with self.subTest(payload=payload[:30]), self.assertRaises(BlueprintError):
                propose_chat_blueprint(self.chat,self.store,session_id=self.session,review_token=self.token,
                                       confirmed=True,env=self.env,transport=self.transport(payload))
        self.assertIsNone(get_custom_blueprint(self.store,self.uid))

    def test_proposal_session_scope_and_stale_source(self):
        from frontier_forge.ai_blueprints import propose_chat_blueprint,apply_chat_blueprint,BlueprintError
        approve_opportunity(self.chat,self.store,session_id=self.session,review_token=self.token,confirmed=True)
        proposal=propose_chat_blueprint(self.chat,self.store,session_id=self.session,review_token=self.token,
                            confirmed=True,env=self.env,transport=self.transport('```json\n'+json.dumps({'fields':self.fields})+'\n```'))
        another=self.chat.new_session()
        with self.assertRaises(BlueprintError):
            apply_chat_blueprint(self.chat,self.store,session_id=another,
                                 proposal_id=proposal['proposal_id'],confirmed=True)
        # Changing source title invalidates previous approval.
        self.store.connection.execute('UPDATE opportunities SET title=? WHERE uid=?',('Changed title',self.uid))
        self.store.connection.commit()
        with self.assertRaises(BlueprintError):
            apply_chat_blueprint(self.chat,self.store,session_id=self.session,
                                 proposal_id=proposal['proposal_id'],confirmed=True)

if __name__=='__main__':unittest.main()
