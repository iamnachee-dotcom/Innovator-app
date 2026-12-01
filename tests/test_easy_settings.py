"""Test first: single-screen Gemini setup, credential boundaries and app integration."""
from __future__ import annotations
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontier_forge.settings import GeminiSettings, SettingsError
from frontier_forge.chatbot import gemini_ready, chat_submit, ChatStore
from frontier_forge.storage import Store
from frontier_forge.settings_ui import settings_page


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.root=tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.db=Path(self.root.name)/'data'/'forge.db'
        self.db.parent.mkdir()
        self.settings=GeminiSettings(str(self.db))

    def test_local_save_and_restart_no_key_in_public_status(self):
        key='MockGeminiKeyNeverToBePrinted00001'
        status=self.settings.save(key,'gemini-2.5-flash',remember=True)
        self.assertTrue(status['gemini_configured'])
        self.assertEqual(status['source'],'saved-on-this-computer')
        self.assertNotIn(key,json.dumps(status))
        self.assertNotIn(key,settings_page('csrf',status))
        self.assertEqual(self.settings.resolved_env()['GEMINI_API_KEY'],key)
        fresh=GeminiSettings(str(self.db))
        self.assertEqual(fresh.resolved_env()['GEMINI_API_KEY'],key)
        self.assertEqual(fresh.status()['model'],'gemini-2.5-flash')
        if os.name=='posix':
            self.assertEqual(stat.S_IMODE(fresh.path.stat().st_mode),0o600)
        fresh.remove()
        self.assertFalse(fresh.path.exists())
        self.assertFalse(fresh.status()['gemini_configured'])

    def test_session_only_key_is_never_written_to_disk(self):
        self.settings.save('privateTestKey000000000','gemini-2.5-flash',remember=False)
        self.assertEqual(self.settings.resolved_env()['GEMINI_API_KEY'],'privateTestKey000000000')
        self.assertFalse(self.settings.path.exists())
        self.assertFalse(GeminiSettings(str(self.db)).status()['gemini_configured'])

    def test_environment_overrides_local_and_is_read_only(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY':'env_key_long_000001','GEMINI_MODEL':'gemini-env-model'}):
            self.assertEqual(self.settings.status()['source'],'environment')
            self.assertEqual(self.settings.resolved_env()['GEMINI_MODEL'],'gemini-env-model')
            with self.assertRaises(SettingsError):
                self.settings.save('anotherKeyLong0000001','gemini-local',remember=True)
            with self.assertRaises(SettingsError):
                self.settings.remove()

    def test_rejects_path_tricks_blank_keys_and_symlink_destination(self):
        with self.assertRaises(SettingsError): self.settings.save('bad/key','gemini-model',remember=True)
        with self.assertRaises(SettingsError): self.settings.save('goodkeywithlength000','../bad',remember=True)
        target=Path(self.root.name)/'elsewhere'
        target.write_text('do not touch')
        self.settings.path.symlink_to(target)
        with self.assertRaises(SettingsError): self.settings.save('goodkeywithlength000','gemini-model',remember=True)
        self.assertEqual(target.read_text(),'do not touch')

    def test_local_save_flows_to_chat_without_setting_process_environment(self):
        self.settings.save('localSavedKey000000000','gemini-2.5-flash',remember=True)
        store=Store(str(self.db)); chat=ChatStore(str(self.db))
        self.addCleanup(store.close); self.addCleanup(chat.close)
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self,n): return b'{"candidates":[{"content":{"parts":[{"text":"Connected answer"}]}}]}'
        def fake(request,timeout):
            self.assertEqual(request.get_header('X-goog-api-key'),'localSavedKey000000000')
            return Response()
        with patch.dict(os.environ,{'GEMINI_API_KEY':'','GEMINI_MODEL':''}):
            result=chat_submit(chat,store,session_id='',message='hello',provider='gemini',env=self.settings.resolved_env(),transport=fake)
        self.assertEqual(result['answer'],'Connected answer')

    def test_bad_saved_file_permissions_rejected_not_read(self):
        self.settings.save('localSavedKey000000000','gemini-2.5-flash',remember=True)
        if os.name=='posix':
            self.settings.path.chmod(0o644)
            with self.assertRaises(SettingsError):
                GeminiSettings(str(self.db)).resolved_env()

    def test_saved_credentials_reach_optional_agent_build(self):
        from unittest.mock import patch
        from frontier_forge.orchestrator import run_pipeline
        from frontier_forge.invention import create_idea
        from frontier_forge.agents import OpportunityAgent
        self.settings.save('MockKeyForPipeline123456','gemini-2.5-flash',remember=True)
        store=Store(str(self.db))
        self.addCleanup(store.close)
        item=OpportunityAgent().run(create_idea('Creator publishing tracker','Web',
                         'We need a way to review content before publishing.'))
        store.upsert(item)
        uid=item.discovery.uid
        self.assertTrue(store.update_status(uid,'approved'))
        with patch('frontier_forge.orchestrator.gemini_analysis',return_value='Mocked AI plan; no provider call') as provider:
            outcome=run_pipeline(store,uid,str(Path(self.root.name)/'output'),ai=True,
                ai_credentials=self.settings.resolved_env())
        self.assertEqual(outcome['qa']['result'],'pass')
        self.assertEqual(provider.call_args.kwargs['key'],'MockKeyForPipeline123456')
        self.assertEqual(provider.call_args.kwargs['model'],'gemini-2.5-flash')
        self.assertTrue((Path(outcome['directory'])/'AI_NOTES.md').is_file())

if __name__=='__main__': unittest.main()
