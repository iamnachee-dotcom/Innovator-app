"""Owner-triggered REAL Gemini smoke check; requires --yes-live and host credentials.

Uses two actual provider calls. No model answers or credentials are printed or saved.
Not included in CI and NEVER falls back to demo mode.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from frontier_forge.chatbot import ChatStore, chat_submit, gemini_ready, ChatError
from frontier_forge.storage import Store
from frontier_forge.settings import GeminiSettings, SettingsError


def main(argv=None):
    ap=argparse.ArgumentParser(description='Explicit, two-request LIVE Gemini chat check; may use provider quota')
    ap.add_argument('--yes-live',action='store_true',help='I approve exactly two real Gemini API requests')
    ap.add_argument('--db',default='data/forge.db',help='Local studio database path (for saved key lookup)')
    args=ap.parse_args(argv)
    if not args.yes_live:
        print('No requests sent. Add --yes-live to approve two real Gemini API calls.')
        return 2
    try:
        credentials=GeminiSettings(args.db).resolved_env()
    except SettingsError:
        print('No requests sent. Local Gemini settings are not readable; check permissions.')
        return 2
    if not gemini_ready(credentials):
        print('No requests sent. Open the app at /settings and add your Gemini key first.')
        return 2
    with tempfile.TemporaryDirectory() as folder:
        path=str(Path(folder)/'chat.sqlite')
        with Store(path) as store:
            chat=ChatStore(path)
            try:
                t0=perf_counter()
                first=chat_submit(chat,store,session_id='',provider='gemini',
                      message='Suggest two measurable tests for a simple community-service scheduling chatbot. Be brief.',
                      env=credentials)
                t1=perf_counter()
                second=chat_submit(chat,store,session_id=first['session_id'],provider='gemini',
                      message='Which of the two tests you just suggested can be checked entirely offline, and why?',
                      env=credentials)
                t2=perf_counter()
                assert first['answer'] and second['answer'] and not first['demo'] and not second['demo']
                assert len(chat.history(first['session_id']))==4
                print(json.dumps({'live_provider_response_received':True,'two_turn_history_persisted':True,
                    'model':credentials['GEMINI_MODEL'],'api_requests':2,
                    'round_trip_ms':[round((t1-t0)*1000),round((t2-t1)*1000)],
                    'answers_saved_or_printed':False,'answer_quality_evaluated':False},indent=2))
                return 0
            except ChatError as e:
                print('Live check failed safely:',str(e))
                return 3
            finally:
                chat.close()

if __name__=='__main__':raise SystemExit(main())
