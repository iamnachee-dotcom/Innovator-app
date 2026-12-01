"""First-run acceptance: onboarding does not require environment-variable editing."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontier_forge.settings import GeminiSettings
from frontier_forge.settings_ui import settings_page


class FirstRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=str(Path(self.tmp.name)/'app-data'/'forge.db')

    def test_launcher_opens_settings_before_first_key_and_chat_after_setup(self):
        from launch import initial_url
        with patch.dict(os.environ, {'GEMINI_API_KEY':'', 'GEMINI_MODEL':''}):
            self.assertEqual(initial_url(self.db), 'http://127.0.0.1:8787/settings')
            GeminiSettings(self.db).save('DummyFirstRunKey123456789', 'gemini-2.5-flash', remember=True)
            self.assertEqual(initial_url(self.db), 'http://127.0.0.1:8787/chat')

    def test_setup_has_easy_model_choice_and_continue_button(self):
        status=GeminiSettings(self.db).status()
        html=settings_page('a-sample-csrf',status)
        self.assertIn('id="show-key"',html)
        self.assertIn('id="save-chat"',html)
        self.assertIn('id="model-suggestions"',html)
        self.assertIn('gemini-2.5-flash',html)
        self.assertIn('id="api-key"',html)
        self.assertIn('Session-only',html)

    def test_unsupported_key_never_printed_on_settings_page(self):
        value='shouldNotBeRendered123456789'
        with patch.dict(os.environ, {'GEMINI_API_KEY':value, 'GEMINI_MODEL':'gemini-2.5-flash'}):
            html=settings_page('csrf',GeminiSettings(self.db).status())
        self.assertNotIn(value,html)
        self.assertIn('environment',html)
