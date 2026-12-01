"""Non-networking, non-secret readiness check. Reports local evidence, not live claims."""
from pathlib import Path
import os
from .settings import GeminiSettings, SettingsError
from .recovery import _validate_sqlite, RecoveryError


def local_readiness(database: str | Path, output_dir: str | Path, *,settings_env:dict|None=None) -> dict:
    db=Path(database)
    output=Path(output_dir)
    try:
        checked=_validate_sqlite(db)
        db_info={'integrity_ok':True,'projects':checked['projects'],'conversations':checked['conversations']}
    except RecoveryError:
        db_info={'integrity_ok':False,'projects':None,'conversations':None}
    try:
        if settings_env is None:
            status=GeminiSettings(str(db)).status()
            configured=status['gemini_configured']
            model=status['model']
        else:
            from .chatbot import gemini_ready
            configured=gemini_ready(settings_env)
            model=settings_env.get('GEMINI_MODEL','') if configured else None
    except SettingsError:
        configured=False;model=None
    return {
        'app':'Frontier Forge Studio', 'database':db_info,
        'gemini':{'configured':bool(configured),'model':model,'live_tested':False,
                  'note':'Configured only. Live provider success requires an explicit connection test.'},
        'output':{'exists':output.is_dir(),'writable':os.access(output,os.W_OK) if output.is_dir() else os.access(output.parent,os.W_OK)},
        'public_hosting':'unsupported', 'execution':'reviewed templates only; untrusted code requires isolated execution',
        'external_requests':0
    }
