"""One-command, loopback-only Frontier Forge Studio launcher."""
from __future__ import annotations
import sys
import threading
import webbrowser

if sys.version_info < (3,11):
    raise SystemExit('Frontier Forge Studio requires Python 3.11 or newer.')

from frontier_forge.webapp import serve
from frontier_forge.settings import GeminiSettings, SettingsError
from frontier_forge.runtime_guard import DatabaseBusy


def initial_url(db: str = 'data/forge.db') -> str:
    """New installations open Setup; existing installations open Chat."""
    try:
        configured=GeminiSettings(db).status()['gemini_configured']
    except (SettingsError,OSError):
        configured=False
    return 'http://127.0.0.1:8787' + ('/chat' if configured else '/settings')


if __name__=='__main__':
    print('Starting Frontier Forge Studio on this computer only. Press Ctrl-C to stop.')
    opener=threading.Timer(1.0,lambda:webbrowser.open(initial_url()))
    opener.daemon=True
    opener.start()
    try:
        serve(db='data/forge.db',port=8787,output_dir='output')
    except DatabaseBusy:
        print('Frontier Forge is already using this database. Close the other copy first.')
        raise SystemExit(2)
    except OSError:
        print('Could not start local server on port 8787. Check whether the app is already open.')
        raise SystemExit(2)
