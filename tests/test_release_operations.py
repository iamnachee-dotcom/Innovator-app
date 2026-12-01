"""Release-critical behavior, added test-first: provider usage, recovery, readiness."""
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from urllib.error import HTTPError

from frontier_forge.chatbot import ChatStore, chat_submit, ChatError
from frontier_forge.storage import Store


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, limit): return self.payload


class ReleaseOperationsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / 'data' / 'forge.db')
        self.store = Store(self.db)
        self.chat = ChatStore(self.db)
        self.addCleanup(self.chat.close)
        self.addCleanup(self.store.close)
        self.env = {'GEMINI_API_KEY':'DUMMY_UNIT_TEST_KEY_NOT_REAL', 'GEMINI_MODEL':'gemini-2.5-flash'}

    def test_provider_usage_is_reported_and_accumulated_without_estimation(self):
        response={'candidates':[{'content':{'parts':[{'text':'Ready.'}]}}],
                  'usageMetadata':{'promptTokenCount':121,'candidatesTokenCount':22,'totalTokenCount':143}}
        first=chat_submit(self.chat,self.store,session_id='',message='Hello',provider='gemini',env=self.env,
                          transport=lambda *_args, **_kwargs: FakeResponse(response))
        self.assertEqual(first['usage']['total_tokens'],143)
        self.assertTrue(first['usage']['provider_reported'])
        second=chat_submit(self.chat,self.store,session_id=first['session_id'],message='Again',provider='gemini',env=self.env,
                           transport=lambda *_args, **_kwargs: FakeResponse(response))
        self.assertEqual(second['session_usage']['total_tokens'],286)
        self.assertEqual(second['session_usage']['model_calls'],2)
        self.assertEqual(self.chat.usage_summary(first['session_id']),second['session_usage'])
        self.assertNotIn(self.env['GEMINI_API_KEY'],json.dumps(second))

    def test_missing_usage_is_not_invented(self):
        response={'candidates':[{'content':{'parts':[{'text':'Okay'}]}}]}
        result=chat_submit(self.chat,self.store,session_id='',message='One',provider='gemini',env=self.env,
                           transport=lambda *_args, **_kwargs: FakeResponse(response))
        self.assertFalse(result['usage']['provider_reported'])
        self.assertIsNone(result['usage']['total_tokens'])
        self.assertEqual(result['session_usage']['model_calls'],1)
        self.assertEqual(result['session_usage']['reported_calls'],0)

    def test_demo_never_counts_as_model_call(self):
        result=chat_submit(self.chat,self.store,session_id='',message='Hello',provider='demo')
        self.assertEqual(result['session_usage']['model_calls'],0)

    def test_provider_errors_are_actionable_but_never_reflect_error_body(self):
        for code, fragment in [(401,'key'),(403,'permission'),(404,'model'),(429,'quota'),(503,'unavailable')]:
            with self.subTest(code=code):
                def broken(*args,**kwargs):
                    raise HTTPError('https://example.test/api',code,'DUMMY_UNIT_TEST_KEY_NOT_REAL',{},
                                    io.BytesIO(b'private request secret'))
                with self.assertRaises(ChatError) as found:
                    chat_submit(self.chat,self.store,session_id='',message='test',provider='gemini',env=self.env,transport=broken)
                self.assertIn(fragment,str(found.exception).lower())
                self.assertNotIn('DUMMY_UNIT_TEST_KEY_NOT_REAL',str(found.exception))
                self.assertEqual(self.chat.total_messages(),0)

    def test_backup_restore_preserves_data_but_not_api_credentials(self):
        from frontier_forge.recovery import create_backup, verify_backup, restore_backup
        chat=chat_submit(self.chat,self.store,session_id='',message='Hello',provider='demo')
        # Credentials live alongside database; must NOT be part of the export.
        private=Path(self.db).parent / '.gemini-local.json'
        private.write_text('SECRET_IN_LOCAL_CREDENTIAL_FILE',encoding='utf-8')
        archive=Path(self.temp.name)/'recovery.zip'
        create_backup(self.db,archive)
        self.assertTrue(verify_backup(archive)['valid'])
        self.assertNotIn(b'SECRET_IN_LOCAL_CREDENTIAL_FILE',archive.read_bytes())
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(sorted(z.namelist()),['database.sqlite3','manifest.json'])
        restored=Path(self.temp.name)/'restored'/'forge.db'
        restore_backup(archive,restored,confirmed=True)
        restored_chat=ChatStore(str(restored))
        try:
            self.assertEqual(len(restored_chat.history(chat['session_id'])),2)
        finally:
            restored_chat.close()
        self.assertFalse((restored.parent/'.gemini-local.json').exists())

    def test_recovery_rejects_tampering_and_does_not_replace_destination(self):
        from frontier_forge.recovery import create_backup, verify_backup, restore_backup, RecoveryError
        archive=Path(self.temp.name)/'good.zip'
        create_backup(self.db,archive)
        with zipfile.ZipFile(archive) as z:
            manifest=z.read('manifest.json')
            data=bytearray(z.read('database.sqlite3'))
        data[-1]^=0xff
        bad=Path(self.temp.name)/'bad.zip'
        with zipfile.ZipFile(bad,'w') as z:
            z.writestr('database.sqlite3',bytes(data))
            z.writestr('manifest.json',manifest)
        self.assertFalse(verify_backup(bad)['valid'])
        existing=Path(self.temp.name)/'existing.db'
        existing.write_bytes(b'PRESERVE')
        with self.assertRaises(RecoveryError):
            restore_backup(bad,existing,confirmed=True)
        self.assertEqual(existing.read_bytes(),b'PRESERVE')
        with self.assertRaises(RecoveryError):
            restore_backup(archive,existing,confirmed=False)

    def test_readiness_is_local_only_and_excludes_secrets(self):
        from frontier_forge.readiness import local_readiness
        status=local_readiness(self.db,Path(self.temp.name)/'output',settings_env=self.env)
        self.assertEqual(status['app'],'Frontier Forge Studio')
        self.assertTrue(status['database']['integrity_ok'])
        self.assertEqual(status['gemini']['configured'],True)
        self.assertEqual(status['gemini']['live_tested'],False)
        self.assertNotIn(self.env['GEMINI_API_KEY'],json.dumps(status))
        self.assertEqual(status['public_hosting'],'unsupported')

if __name__=='__main__': unittest.main()

class ModelDiscoveryTests(unittest.TestCase):
    def test_model_list_uses_saved_key_header_and_filters_generation_models(self):
        from frontier_forge.settings import GeminiSettings
        with tempfile.TemporaryDirectory() as d:
            settings=GeminiSettings(str(Path(d)/'forge.db'))
            settings.save('DUMMY_VALID_KEY_NOT_REAL','gemini-2.5-flash',remember=False)
            requests=[]
            def fake(req,timeout):
                requests.append(req)
                return FakeResponse({'models':[
                    {'name':'models/gemini-3.8-flash','supportedGenerationMethods':['generateContent']},
                    {'name':'models/embedding-001','supportedGenerationMethods':['embedContent']},
                    {'name':'models/evil<script>','supportedGenerationMethods':['generateContent']},
                    {'name':'models/gemini-2.5-flash','supportedGenerationMethods':['generateContent']}
                ]})
            result=settings.available_models(transport=fake)
            self.assertEqual(result['models'],['gemini-2.5-flash','gemini-3.8-flash'])
            self.assertEqual(len(requests),1)
            self.assertNotIn('DUMMY_VALID_KEY_NOT_REAL',requests[0].full_url)
            self.assertEqual(requests[0].get_header('X-goog-api-key'),'DUMMY_VALID_KEY_NOT_REAL')

    def test_model_list_does_not_guess_on_missing_key_or_network_error(self):
        from frontier_forge.settings import GeminiSettings, SettingsError
        with tempfile.TemporaryDirectory() as d:
            settings=GeminiSettings(str(Path(d)/'forge.db'))
            with self.assertRaises(SettingsError):settings.available_models()
            settings.save('DUMMY_VALID_KEY_NOT_REAL','gemini-2.5-flash',remember=False)
            with self.assertRaises(SettingsError):
                settings.available_models(transport=lambda *_a,**_k: (_ for _ in ()).throw(OSError('private secret')))

class LiveStatusTests(unittest.TestCase):
    def test_success_marker_is_process_local_and_reset_on_key_change(self):
        from frontier_forge.settings import GeminiSettings
        with tempfile.TemporaryDirectory() as d:
            db=str(Path(d)/'forge.db')
            a=GeminiSettings(db)
            a.save('DUMMY_VALID_KEY_NOT_REAL','gemini-2.5-flash',remember=False)
            self.assertFalse(a.status()['live_verified'])
            a.mark_live_verified()
            self.assertTrue(a.status()['live_verified'])
            self.assertFalse(GeminiSettings(db).status()['live_verified'])
            a.save('DUMMY_NEW_KEY_NOT_REAL','gemini-2.5-flash',remember=False)
            self.assertFalse(a.status()['live_verified'])

class StoreOnlyBackup(unittest.TestCase):
    def test_cli_initialized_database_can_be_backed_up_before_chat_first_run(self):
        from frontier_forge.recovery import create_backup,verify_backup,restore_backup
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'forge.db';archive=Path(d)/'data.zip';restored=Path(d)/'restored.db'
            store=Store(str(db));store.close()   # ChatStore tables do not exist yet.
            create_backup(db,archive)
            self.assertTrue(verify_backup(archive)['valid'])
            restore_backup(archive,restored,confirmed=True)
            other=ChatStore(str(restored))
            try:self.assertEqual(other.total_messages(),0)
            finally:other.close()
