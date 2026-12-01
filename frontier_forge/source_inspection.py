"""Human-triggered, read-only provenance inspection of an exact chat research finding.

This checks GitHub's repository metadata and optionally README content; it cannot
verify correctness, authorship, licenses for all files, user demand or novelty.
"""
from __future__ import annotations

import base64
import hashlib
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from .chatbot import ChatStore, ChatError
from .sources import fetch_json, SourceError, truncate


class InspectError(ValueError):
    """Safe refusal to inspect a missing, invalid or unsuitable saved research lead."""


REPO_URL=re.compile(r'https://github\.com/([A-Za-z0-9_.-]{1,80})/([A-Za-z0-9_.-]{1,100})')


def inspect_finding(chat: ChatStore, *, session_id: str, report_id: int,
                    index: int, fetcher=None) -> dict:
    if type(index) is not int or index < 0:
        raise InspectError('Choose one valid research result.')
    report=chat.research_get(session_id,report_id)
    results=report.get('findings',[])
    if index>=len(results): raise InspectError('Research result does not exist.')
    item=results[index]
    if item.get('is_demo') or item.get('origin') != 'github' or not item.get('promotable'):
        raise InspectError('Only a public GitHub search result can be inspected here.')
    source=item.get('url','')
    match=REPO_URL.fullmatch(source)
    if not match: raise InspectError('Source URL is not a canonical GitHub repository.')
    repo=f'{match.group(1)}/{match.group(2)}'
    get=fetcher or fetch_json
    api=f'https://api.github.com/repos/{repo}'
    try:
        data=get(api)
    except (SourceError, OSError, UnicodeError, TypeError, ValueError) as exc:
        raise InspectError('GitHub metadata could not be inspected. Check connectivity and try again.') from None
    if (not isinstance(data,dict) or data.get('full_name') != repo or data.get('html_url') != source):
        raise InspectError('GitHub repository identity did not match the saved source.')
    license_info=data.get('license')
    license_id=(license_info.get('spdx_id') if isinstance(license_info,dict) else None)
    if not isinstance(license_id,str) or not re.fullmatch(r'[A-Za-z0-9_.+-]{1,60}',license_id): license_id='unknown'
    stars=data.get('stargazers_count')
    if type(stars) is not int or stars<0: stars=None
    archived=data.get('archived') if type(data.get('archived')) is bool else None
    inspected={
        'origin':'github', 'source_url':source,'metadata_url':api,
        'inspected_at_utc':datetime.now(timezone.utc).isoformat(),
        'status':'metadata-only', 'license_reported':license_id,
        'stars_reported':stars,'archived_reported':archived,
        'pushed_at_reported':truncate(data.get('pushed_at'),40),
        'readme_excerpt':'','readme_sha256':'','readme_url':'',
        'warnings':[], 'limitations':[
            'This does not prove source claims, product usefulness, novelty, authenticity of contributors, or commercial license suitability.',
            'GitHub repository metadata and README are publisher-controlled sources, not independent corroboration.',
        ], 'model_calls':0,
    }
    try:
        readme=get(api+'/readme')
        if not isinstance(readme,dict) or readme.get('encoding')!='base64' or not isinstance(readme.get('content'),str):
            raise ValueError('Unsupported README format')
        encoded=readme['content']
        if len(encoded)>150_000: raise ValueError('README too large')
        raw=base64.b64decode(re.sub(r'\s+','',encoded),validate=True)
        if len(raw)>80_000: raise ValueError('README too large')
        text=raw.decode('utf-8')
        if not text.strip(): raise ValueError('Empty README')
        inspected['readme_sha256']=hashlib.sha256(raw).hexdigest()
        inspected['readme_excerpt']=truncate(text,900)
        inspected['readme_url']=source+'#readme'
        inspected['status']='source-inspected'
    except (SourceError,OSError,UnicodeError,TypeError,ValueError):
        inspected['warnings'].append('README unavailable or invalid; only GitHub repository metadata inspected.')
    chat.save_inspection(session_id,report_id,index,inspected)
    return {'session_id':session_id,'report_id':report_id,'index':index,**inspected}
