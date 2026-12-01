"""Local, attribution-preserving evidence and self-reported baseline evaluations."""
from __future__ import annotations
import hashlib
import math
import json
import ipaddress
from urllib.parse import urlparse

KINDS=frozenset(('primary','secondary','alternative','counterevidence','interview','documentation'))


def _public_link(url: str) -> str:
    if not isinstance(url,str) or len(url)>800:
        raise ValueError('Evidence URL missing or too long')
    p=urlparse(url)
    try:
        allowed = (p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password
                   and p.port in (None,443))
    except ValueError:
        allowed = False
    if not allowed:
        raise ValueError('Only public HTTPS evidence URLs')
    host=p.hostname.rstrip('.').lower()
    if '.' not in host or host.endswith(('.local','.invalid','.internal','.test','.localhost')) or host in ('localhost',):
        raise ValueError('Local or non-public hostname')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError('IP address links not accepted as evidence')
    return url


def append_evidence(store, uid: str, url: str, observation: str, kind: str) -> dict:
    if not store.get(uid):
        raise ValueError('Project missing')
    url=_public_link(url)
    if kind not in KINDS or not isinstance(observation,str) or not 5 <= len(observation.strip()) <= 1200:
        raise ValueError('Invalid evidence annotation')
    digest=hashlib.sha256((uid+'\n'+kind+'\n'+url+'\n'+observation.strip()).encode()).hexdigest()
    with store.connection:
        store.connection.execute('''INSERT OR IGNORE INTO evidence_items(id,uid,url,observation,kind,verification)
                    VALUES (?,?,?,?,?,?)''',(digest[:24],uid,url,observation.strip(),kind,'unverified-recorded-link'))
    return {'id':digest[:24],'uid':uid,'url':url,'kind':kind,'observation':observation.strip(),
            'verification':'unverified-recorded-link'}


def summarize_evidence(store, uid: str) -> dict:
    rows=store.connection.execute('SELECT id,url,observation,kind,verification,created_at FROM evidence_items WHERE uid=? ORDER BY created_at,id',(uid,)).fetchall()
    return {'uid':uid,'count':len(rows), 'independently_verified':False,
            'note':'Source links are owner annotations; no corroboration, authenticity or independence established.',
            'items':[dict(row) for row in rows]}


def record_trial(store, uid: str, metric: str, baseline: float, candidate: float,
                 unit: str, *, lower_is_better: bool=True) -> dict:
    if not store.get(uid): raise ValueError('Project missing')
    if not isinstance(metric,str) or not 2 <= len(metric) <= 60 or not isinstance(unit,str) or not 1 <= len(unit) <= 30:
        raise ValueError('Metric or unit is invalid')
    if type(lower_is_better) is not bool:
        raise ValueError('Direction must be boolean')
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in (baseline,candidate)) or baseline<=0 or candidate<0:
        raise ValueError('Baseline must be positive and values finite and nonnegative')
    pct=100 * (baseline-candidate if lower_is_better else candidate-baseline) / baseline
    outcome={'uid':uid,'metric':metric,'baseline':baseline,'candidate':candidate,'unit':unit,
             'lower_is_better':lower_is_better,'improvement_percent':round(pct,3),
             'evidence_status':'self-reported','replicated':False,'validated_benefit':False}
    with store.connection:
        cur=store.connection.execute('''INSERT INTO experiment_trials(uid,metric,baseline,candidate,unit,lower_is_better,improvement_percent)
                                 VALUES (?,?,?,?,?,?,?)''',(uid,metric,baseline,candidate,unit,int(lower_is_better),outcome['improvement_percent']))
    outcome['trial_id']=cur.lastrowid
    return outcome


def evaluation_report(store,uid: str) -> dict:
    trials=[]
    for row in store.connection.execute('''SELECT * FROM experiment_trials WHERE uid=? ORDER BY trial_id DESC LIMIT 100''',(uid,)):
        item=dict(row)
        item['lower_is_better']=bool(item['lower_is_better'])
        trials.append(item)
    return {'uid':uid,'trials':trials,'evidence_status':'self-reported only',
            'note':'Numerical calculations use owner-entered values, not independently reproduced measurements.'}
