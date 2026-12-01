"""Human-approval-gated bridge from a session-scoped research report to Studio QA.

Never invoke this from model text or automatic parsing. UI endpoints require a
fresh user event, CSRF, an explicit review and an explicit approval/build click.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from secrets import token_urlsafe

from .chatbot import ChatStore, ChatError
from .research_tools import ResearchInputError
from .sources import stable_id
from .orchestrator import run_pipeline


class ActionError(ValueError):
    """An invalid, stale or unauthorized chat action was refused."""


def _resolve(chat, store, session_id: str, report_id: int, index: int) -> dict:
    if type(index) is not int or index<0: raise ActionError('Select a valid research finding.')
    report=chat.research_get(session_id,report_id)
    items=report.get('findings',[])
    if index>=len(items): raise ActionError('Research finding unavailable.')
    finding=items[index]
    if finding.get('is_demo'): raise ActionError('Fictional results cannot become approved builds.')
    if finding.get('origin')=='saved' and finding.get('local_uid'):
        uid=finding['local_uid']
    elif finding.get('origin')=='github' and re.fullmatch(r'https://github\.com/[\w.-]{1,80}/[\w.-]{1,100}',finding.get('url','')):
        uid=stable_id('github-repository',finding['url'])
    elif finding.get('origin')=='arxiv' and re.fullmatch(r'https://(?:www\.)?arxiv\.org/abs/\d{4}\.\d{4,6}(?:v\d+)?',finding.get('url','')):
        uid=stable_id('arxiv-paper',finding['url'])
    else:
        raise ActionError('Research result cannot be linked to a reviewed Studio opportunity.')
    record=store.get(uid)
    if not record or record['is_demo']:
        raise ActionError('Save this lead as an opportunity before reviewing its build.')
    if record['source_url'] != finding.get('url',''):
        raise ActionError('The source URL changed since the research report.')
    return record


def _fingerprint(record: dict) -> str:
    """Reject changed source details between review and approval/build."""
    keys=('uid','title','sector','source','source_url','summary','status')
    return hashlib.sha256(json.dumps({k:record[k] for k in keys},sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def _source_fingerprint(record: dict) -> str:
    keys=('uid','title','sector','source','source_url','summary')
    return hashlib.sha256(json.dumps({k:record[k] for k in keys},sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def review_opportunity(chat, store, *, session_id: str, report_id: int,index: int) -> dict:
    record=_resolve(chat,store,session_id,report_id,index)
    if record['status'] not in ('new','rejected','approved','built'):
        raise ActionError('Opportunity cannot be reviewed.')
    token=token_urlsafe(24)
    expiry=int(time.time())+900
    with chat.connection:
        chat.connection.execute('''INSERT INTO chat_action_reviews
            (token,session_id,report_id,item_index,uid,fingerprint,status,expires_at)
            VALUES (?,?,?,?,?,?,?,?)''',
            (token,session_id,report_id,index,record['uid'],_fingerprint(record),'pending',expiry))
    inspection=chat.inspection_get(session_id,report_id,index)
    return {'review_token':token,'session_id':session_id,'uid':record['uid'],
            'title':record['title'],'sector':record['sector'],'source_url':record['source_url'],
            'summary':record['summary'][:400], 'status':record['status'],
            'evidence_strength':record['evidence_strength'],
            'inspection':inspection, 'expires_in_seconds':900,
            'limitations':['This is an unverified research lead, not evidence of market demand or novelty.',
                           'Approval authorizes a local template-based product experiment, not public deployment.',
                           'Builds are offline by default; no Gemini requests are made by this action.'],
            'next_action':'Approve explicitly, then build in a separate step.',
            'model_calls':0}


def _review(chat, session_id: str, review_token: str):
    if not isinstance(review_token,str) or len(review_token)>80:
        raise ActionError('Invalid review token.')
    if not chat.valid_session(session_id):raise ActionError('Unknown conversation.')
    row=chat.connection.execute('''SELECT * FROM chat_action_reviews
        WHERE token=? AND session_id=?''',(review_token,session_id)).fetchone()
    if not row or row['expires_at']<int(time.time()):
        raise ActionError('Review expired, or not part of this conversation.')
    return dict(row)


def approve_opportunity(chat, store, *, session_id: str, review_token: str, confirmed: bool) -> dict:
    if confirmed is not True:raise ActionError('Explicit approval confirmation required.')
    review=_review(chat,session_id,review_token)
    if review['status']!='pending': raise ActionError('This review has already been consumed.')
    record=_resolve(chat,store,session_id,review['report_id'],review['item_index'])
    if record['uid']!=review['uid'] or _fingerprint(record)!=review['fingerprint']:
        raise ActionError('Opportunity changed since review. Review again.')
    if record['status'] not in ('new','rejected'):
        raise ActionError('Only a new or rejected opportunity may be approved here.')
    if not store.update_status(record['uid'],'approved'):
        raise ActionError('Approval could not be recorded.')
    with chat.connection:
        chat.connection.execute('''UPDATE chat_action_reviews SET status='approved',fingerprint=?
            WHERE token=? AND session_id=? AND status='pending' ''',
            (_source_fingerprint(record),review_token,session_id))
    return {'uid':record['uid'],'status':'approved','model_calls':0,
            'note':'Human-approved for a local offline experiment. Click Build separately.'}


def build_opportunity(chat,store,*,session_id:str,review_token:str,confirmed:bool,output_dir) -> dict:
    if confirmed is not True:raise ActionError('Explicit build confirmation required.')
    review=_review(chat,session_id,review_token)
    if review['status'] != 'approved':
        raise ActionError('Approve this reviewed opportunity before requesting a build.')
    record=_resolve(chat,store,session_id,review['report_id'],review['item_index'])
    if record['uid']!=review['uid'] or _source_fingerprint(record)!=review['fingerprint']:
        raise ActionError('Opportunity source changed since approval.')
    if record['status']!='approved':
        raise ActionError('Opportunity is not in approved state.')
    result=run_pipeline(store,record['uid'],output_dir,ai=False,live=False)
    with chat.connection:
        chat.connection.execute('''UPDATE chat_action_reviews SET status='built'
            WHERE token=? AND session_id=? AND status='approved' ''',(review_token,session_id))
    return {'uid':record['uid'],'status':'built','run_id':result['run_id'],
            'qa':result['qa'],'model_calls':0,'artifact_links':[
                f"/artifact/{record['uid']}/index.html",f"/artifact/{record['uid']}/domain_app.html",
                f"/artifact/{record['uid']}/pilot_site.html",f"/export/{record['uid']}",
                f"/code-export/{record['uid']}"]}
