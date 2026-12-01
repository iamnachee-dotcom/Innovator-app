"""Chat milestone tests: real transport contract, local persistence, cost/security boundaries."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontier_forge.chatbot import ChatStore, ChatError, chat_submit, gemini_reply, gemini_ready
from frontier_forge.storage import Store


class FakeResponse:
    def __init__(self, content):
        self.content = json.dumps(content).encode('utf-8')
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, max_bytes): return self.content


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db = str(Path(self.folder.name) / 'forge.db')
        self.store = Store(self.db)
        self.chat = ChatStore(self.db)
        self.addCleanup(self.chat.close)
        self.addCleanup(self.store.close)

    def test_demo_persists_two_turns_and_reopens(self):
        first = chat_submit(self.chat, self.store, session_id='', message='Hello', provider='demo')
        self.assertTrue(first['demo'])
        self.assertIn('scripted', first['answer'].lower())
        second = chat_submit(self.chat, self.store, session_id=first['session_id'], message='Show projects', provider='demo')
        self.assertEqual(second['session_id'], first['session_id'])
        self.assertEqual([m['role'] for m in self.chat.history(first['session_id'])], ['user','assistant','user','assistant'])
        reopened = ChatStore(self.db)
        try: self.assertEqual(len(reopened.history(first['session_id'])), 4)
        finally: reopened.close()

    def test_forged_session_and_large_input_rejected(self):
        with self.assertRaises(ChatError):
            chat_submit(self.chat, self.store, session_id='x'*24, message='Hello', provider='demo')
        with self.assertRaises(ChatError):
            chat_submit(self.chat, self.store, session_id='', message='A'*2100, provider='demo')
        with self.assertRaises(ChatError):
            chat_submit(self.chat, self.store, session_id='', message='\x00invalid', provider='demo')
        with self.assertRaises(ChatError):
            self.chat.history('not-a-session')
        with self.assertRaises(ChatError):
            chat_submit(self.chat, self.store, session_id='', message='hello', provider='untrusted')

    def test_gemini_requires_both_credentials_and_no_silent_demo_fallback(self):
        self.assertFalse(gemini_ready({'GEMINI_API_KEY':'','GEMINI_MODEL':'gemini-x'}))
        with self.assertRaises(ChatError):
            chat_submit(self.chat, self.store, session_id='', message='Hello', provider='gemini', env={})
        self.assertEqual(self.chat.total_messages(), 0)
        self.assertEqual(self.chat.connection.execute('SELECT COUNT(*) FROM chat_sessions').fetchone()[0],0)

    def test_gemini_transport_multiturn_key_only_header_and_bounded_output(self):
        calls=[]
        def fake_transport(request, timeout):
            calls.append((request, timeout))
            return FakeResponse({'candidates':[{'content':{'parts':[{'text':'Live adapter fake response'}]}}]})
        env={'GEMINI_API_KEY':'TOPSECRET','GEMINI_MODEL':'gemini-2.5-flash','FORGE_CHAT_OUTPUT_TOKENS':'120000'}
        first=chat_submit(self.chat,self.store,session_id='',message='First',provider='gemini',transport=fake_transport,env=env)
        second=chat_submit(self.chat,self.store,session_id=first['session_id'],message='Second',provider='gemini',transport=fake_transport,env=env)
        self.assertFalse(first['demo'])
        self.assertEqual(second['answer'], 'Live adapter fake response')
        req=calls[-1][0]
        self.assertNotIn('TOPSECRET',req.full_url)
        self.assertEqual(req.get_header('X-goog-api-key'),'TOPSECRET')
        payload=json.loads(req.data)
        self.assertEqual(payload['contents'][-1]['parts'][0]['text'],'Second')
        self.assertEqual([p['role'] for p in payload['contents']], ['user','model','user'])
        self.assertLessEqual(payload['generationConfig']['maxOutputTokens'],800)
        self.assertEqual(calls[-1][1],25)
        self.assertIn('systemInstruction',payload)

    def test_gemini_errors_are_masked_not_persisted(self):
        def broken(request,timeout):
            raise OSError('TOPSECRET accident')
        env={'GEMINI_API_KEY':'TOPSECRET','GEMINI_MODEL':'gemini-2.5-flash'}
        with self.assertRaises(ChatError) as err:
            chat_submit(self.chat,self.store,session_id='',message='Hi',provider='gemini',transport=broken,env=env)
        self.assertNotIn('TOPSECRET',str(err.exception))
        self.assertEqual(self.chat.total_messages(),0)
        self.assertEqual(self.chat.connection.execute('SELECT count(*) FROM chat_sessions').fetchone()[0],0)

    def test_read_only_context_opt_in_only(self):
        # Shared context is not loaded without explicit opt-in.
        calls=[]
        def fake_transport(request,timeout):
            calls.append(json.loads(request.data))
            return FakeResponse({'candidates':[{'content':{'parts':[{'text':'OK'}]}}]})
        env={'GEMINI_API_KEY':'test','GEMINI_MODEL':'gemini-2.5-flash'}
        from frontier_forge.invention import create_idea
        from frontier_forge.agents import OpportunityAgent
        self.store.upsert(OpportunityAgent().run(create_idea('Very private notes','Web','Track private customer followups.')))
        chat_submit(self.chat,self.store,session_id='',message='Hello',provider='gemini',env=env,transport=fake_transport)
        chat_submit(self.chat,self.store,session_id='',message='Hello',provider='gemini',env=env,transport=fake_transport,include_context=True)
        self.assertNotIn('Very private notes',json.dumps(calls[0]))
        self.assertIn('Very private notes',json.dumps(calls[1]))

    def test_provider_change_requires_new_session_not_fake_gemini_history(self):
        r=chat_submit(self.chat,self.store,session_id='',message='Hello',provider='demo')
        with self.assertRaises(ChatError):
            chat_submit(self.chat,self.store,session_id=r['session_id'],message='Real AI now',provider='gemini',
                        env={'GEMINI_API_KEY':'test','GEMINI_MODEL':'gemini-2.5-flash'})
        self.assertEqual(len(self.chat.history(r['session_id'])),2)

    def test_delete_conversation_erases_both_messages_and_session(self):
        result=chat_submit(self.chat,self.store,session_id='',message='Hello',provider='demo')
        self.assertEqual(self.chat.total_messages(),2)
        self.chat.delete_session(result['session_id'])
        self.assertEqual(self.chat.total_messages(),0)
        with self.assertRaises(ChatError): self.chat.history(result['session_id'])

    def test_chat_ui_safe_rendering(self):
        from frontier_forge.chat_ui import chat_page
        doc=chat_page('csrf-token',False)
        self.assertIn('Scripted offline demo',doc)
        self.assertIn('textContent',doc)
        self.assertIn('Chat with Frontier Forge',doc)
        self.assertNotIn('innerHTML',doc)
        self.assertIn('Not connected',doc)


if __name__=='__main__': unittest.main()
