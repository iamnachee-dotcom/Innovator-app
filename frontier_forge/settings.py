"""Explicit Gemini credentials for a LOOPBACK-ONLY local studio.

Credentials are never returned by status or HTTP. Optional persistent mode uses a
user-private local file (plaintext at rest, not a secret vault); session-only
mode stays in process memory. Environment variables override UI configuration.
"""
from __future__ import annotations

import json
import os
import re
import stat
import tempfile
from urllib.request import Request, urlopen
from pathlib import Path

from .llm import MODEL_PATTERN

_KEY_PATTERN = re.compile(r'^[A-Za-z0-9_-]{8,200}$')
_DEFAULT_MODEL = 'gemini-2.5-flash'


class SettingsError(ValueError):
    """Safe user-facing setup error; never contains supplied key or payload."""


class GeminiSettings:
    def __init__(self, db: str):
        self.path = Path(db).parent / '.gemini-local.json'
        self._session: dict[str, str] | None = None
        self._live_verified = False  # Only true after an actual provider response in this process.

    def _environment(self) -> dict[str, str] | None:
        key = os.environ.get('GEMINI_API_KEY', '')
        if not key:
            return None
        model = os.environ.get('GEMINI_MODEL') or _DEFAULT_MODEL
        if not MODEL_PATTERN.fullmatch(model):
            raise SettingsError('Environment GEMINI_MODEL is not a valid model name.')
        return {'GEMINI_API_KEY': key, 'GEMINI_MODEL': model}

    def _read_saved(self) -> dict[str, str] | None:
        if self.path.is_symlink():
            raise SettingsError('Credential file is a link; refusing to read it.')
        if not self.path.exists():
            return None
        try:
            metadata = self.path.stat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > 4096:
                raise SettingsError('Credential file is not a valid local settings file.')
            if os.name == 'posix' and stat.S_IMODE(metadata.st_mode) & 0o077:
                raise SettingsError('Credential file permissions are too broad. Restrict it to owner-only.')
            # Protect against replaced path or unexpected content as far as reasonable
            # for a single-user local app (not an adversarial filesystem boundary).
            payload = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(payload, dict) or set(payload) != {'GEMINI_API_KEY','GEMINI_MODEL'}:
                raise SettingsError('Credential file format is invalid.')
            self._validate(payload['GEMINI_API_KEY'], payload['GEMINI_MODEL'])
            return payload
        except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, SettingsError):
                raise
            raise SettingsError('Credential file could not be read. Check local permissions.') from None

    @staticmethod
    def _validate(key: str, model: str):
        if not isinstance(key, str) or not _KEY_PATTERN.fullmatch(key):
            raise SettingsError('Enter a valid Gemini API key using only letters, numbers, _ or -.')
        if not isinstance(model, str) or not MODEL_PATTERN.fullmatch(model):
            raise SettingsError('Enter a valid Gemini model identifier, such as gemini-2.5-flash.')

    def _active(self) -> tuple[dict[str, str] | None, str]:
        env = self._environment()
        if env:
            return env, 'environment'
        if self._session:
            return self._session, 'session-only'
        saved = self._read_saved()
        return saved, 'saved-on-this-computer' if saved else 'not-configured'

    def status(self) -> dict:
        active, source = self._active()
        return {'gemini_configured': bool(active), 'model': active['GEMINI_MODEL'] if active else _DEFAULT_MODEL,
                'source': source, 'provider': 'Gemini REST', 'live_verified': self._live_verified,
                'storage_notice': 'Saved keys are plaintext in an owner-private local file, not encrypted.'}

    def resolved_env(self) -> dict[str, str]:
        active, _ = self._active()
        if not active:
            return {}
        result = dict(active)
        if os.environ.get('FORGE_CHAT_OUTPUT_TOKENS'):
            result['FORGE_CHAT_OUTPUT_TOKENS'] = os.environ['FORGE_CHAT_OUTPUT_TOKENS']
        return result

    def mark_live_verified(self) -> None:
        if not self._active()[0]:
            raise SettingsError('Configure Gemini before recording a live response.')
        self._live_verified=True

    def save(self, key: str, model: str, *, remember: bool) -> dict:
        if self._environment():
            raise SettingsError('This app uses an environment-provided key. Update it on the host computer.')
        self._validate(key, model)
        if not isinstance(remember, bool):
            raise SettingsError('Choose session-only or remember on this computer.')
        self._live_verified=False
        settings = {'GEMINI_API_KEY': key, 'GEMINI_MODEL': model}
        if not remember:
            if self.path.is_symlink():
                raise SettingsError('Credential path is a link; refusing to modify it.')
            self.path.unlink(missing_ok=True)
            self._session = settings
            return self.status()
        parent = self.path.parent
        if parent.is_symlink() or self.path.is_symlink():
            raise SettingsError('Credential destination is a link; refusing to write it.')
        parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            fd, temp_path = tempfile.mkstemp(prefix='.gemini-tmp-', dir=parent)
            os.chmod(temp_path, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as file:
                json.dump(settings, file, ensure_ascii=True)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, self.path)
            self._session = None
        except OSError:
            raise SettingsError('Could not save credentials. Check local folder permissions.') from None
        finally:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)
        return self.status()

    def available_models(self, *, transport=None) -> dict:
        """Explicit one-call key-scoped discovery; never returns secrets or guesses eligibility."""
        credentials=self.resolved_env()
        if not credentials:
            raise SettingsError('Save your Gemini key before loading available models.')
        req=Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=100',
                    method='GET',headers={'x-goog-api-key':credentials['GEMINI_API_KEY'],
                                           'User-Agent':'FrontierForge/1.0'})
        try:
            with (transport or urlopen)(req,timeout=12) as response:
                raw=response.read(100_001)
            if len(raw)>100_000:raise ValueError('Large response')
            obj=json.loads(raw)
            if not isinstance(obj,dict) or not isinstance(obj.get('models'),list):
                raise ValueError('Unexpected provider response')
            models=set()
            for item in obj['models'][:100]:
                if not isinstance(item,dict):continue
                name=item.get('name','')
                methods=item.get('supportedGenerationMethods',[])
                if (isinstance(name,str) and name.startswith('models/') and
                    isinstance(methods,list) and 'generateContent' in methods):
                    clean=name[7:]
                    if MODEL_PATTERN.fullmatch(clean):models.add(clean)
            return {'models':sorted(models),'provider':'Gemini',
                    'verified_for':'model listing only, not inference success',
                    'api_requests':1}
        except (OSError, ValueError, TypeError, KeyError):
            raise SettingsError('Could not load models from Gemini. Check your key, connection or quota; you can enter a model manually.') from None

    def remove(self) -> dict:
        if self._environment():
            raise SettingsError('Environment-provided credentials must be removed on the host computer.')
        if self.path.is_symlink():
            raise SettingsError('Credential path is a link; refusing to modify it.')
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            raise SettingsError('Could not remove saved credentials.') from None
        self._session = None
        self._live_verified=False
        return self.status()
