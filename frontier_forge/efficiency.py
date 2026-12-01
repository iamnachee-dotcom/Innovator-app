"""Offline-safe, auditable public HTTP cache and input-budget helpers.

No API-key endpoints, cookies, private requests, or arbitrary URLs are cached.
Never conceals errors behind stale data; TTL is explicit. No extra libraries.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES=1_000_000
ALLOWED_HOSTS={'api.github.com','hacker-news.firebaseio.com','rss.arxiv.org','www.youtube.com'}


def compact_text(value:str, *, max_chars:int=1100) -> str:
    if max_chars<0:raise ValueError('Negative text budget')
    parts=re.findall(r'\S+', str(value))
    out=[]; used=0
    for token in parts:
        if out and out[-1] == token:
            continue
        extra=(1 if out else 0)+len(token)
        if used+extra>max_chars:break
        out.append(token);used+=extra
    return ' '.join(out)


def prompt_estimate(text:str)->int:
    """Crude chars/4 estimate, NEVER provider billing or exact tokenizer output."""
    return (len(text)+3)//4


class CachedHTTP:
    def __init__(self, root:Path, *, default_ttl:int=900, enabled:bool=True, clock=None):
        if not 1<=default_ttl<=86400:raise ValueError('Invalid TTL')
        self.root=Path(root)
        self.default_ttl=default_ttl
        self.enabled=enabled
        self.clock=clock or time.time
        self.hits=0;self.network=0

    @staticmethod
    def _check_url(url:str)->None:
        parsed=urlsplit(url)
        if parsed.scheme!='https' or parsed.hostname not in ALLOWED_HOSTS or parsed.username or parsed.password or parsed.fragment or parsed.port:
            raise ValueError('Cache supports allowlisted public HTTPS endpoints only')
        if len(url)>700 or any(x in parsed.query.lower() for x in ('token=','key=','secret=','auth=')):
            raise ValueError('URL contains possible secret or excessive query string')
        if parsed.hostname=='api.github.com' and not (parsed.path.startswith('/repos/') or parsed.path.startswith('/search/repositories')):
            raise ValueError('GitHub endpoint not allowlisted')
        if parsed.hostname=='hacker-news.firebaseio.com' and not parsed.path.startswith('/v0/'):
            raise ValueError('News endpoint not allowlisted')
        if parsed.hostname=='rss.arxiv.org' and (not re.fullmatch(r'/rss/(cs\.AI|cs\.RO|q-bio\.QM|cs\.HC)',parsed.path) or parsed.query):
            raise ValueError('arXiv feed not allowlisted')
        if parsed.hostname=='www.youtube.com' and (parsed.path!='/feeds/videos.xml' or
            not re.fullmatch(r'channel_id=UC[a-zA-Z0-9_-]{22}',parsed.query)):
            raise ValueError('YouTube public feed not allowlisted')

    def _key(self,url:str)->str:
        return hashlib.sha256(url.encode('utf-8')).hexdigest()

    def fetch(self,url:str,fetcher, *, ttl:int|None=None)->bytes:
        self._check_url(url)
        ttl=self.default_ttl if ttl is None else ttl
        if not 0<=ttl<=86400:raise ValueError('Invalid TTL')
        path=self.root/(self._key(url)+'.json')
        if self.enabled and ttl>0 and path.exists() and not path.is_symlink():
            try:
                record=json.loads(path.read_text(encoding='utf-8'))
                raw=bytes.fromhex(record['payload_hex'])
                if (record['url']==url and float(record['expires'])>self.clock() and
                    len(raw)<=MAX_BYTES and hashlib.sha256(raw).hexdigest()==record['sha256']):
                    self.hits+=1;return raw
            except (OSError,ValueError,KeyError,TypeError,OverflowError):pass
        self.network+=1
        payload=fetcher()
        if not isinstance(payload,bytes) or len(payload)>MAX_BYTES:raise ValueError('Invalid cache payload')
        if self.enabled and ttl>0:
            self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
            record={'url':url, 'expires':self.clock()+ttl,
                    'sha256':hashlib.sha256(payload).hexdigest(),'payload_hex':payload.hex()}
            # Unique temporary file, then atomic rename. Never write raw source URLs as paths.
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=self.root,prefix='.cache-',delete=False) as tmp:
                json.dump(record,tmp)
                name=tmp.name
            os.replace(name,path)
        return payload

    def stats(self)->dict:
        return {'cache_hits':self.hits, 'network_requests':self.network,
                'estimated_saved_requests':self.hits, 'note':'Counts this process only; no fabricated token or cost savings.'}


def create_public_cache()->CachedHTTP:
    enabled=os.getenv('FORGE_HTTP_CACHE','1')!='0'
    try:ttl=int(os.getenv('FORGE_HTTP_CACHE_TTL','900'))
    except ValueError:ttl=900
    ttl=max(60,min(86400,ttl))
    return CachedHTTP(Path(os.getenv('FORGE_HTTP_CACHE_DIR','data/http-cache')),default_ttl=ttl,enabled=enabled)

PUBLIC_CACHE=create_public_cache()
