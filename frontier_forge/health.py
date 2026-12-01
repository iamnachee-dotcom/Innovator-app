"""Honest feed health signals: DNS is not HTTP success and partial is not complete."""
from __future__ import annotations
import socket
from datetime import datetime, timezone
from urllib.parse import urlsplit
from .sources import SourceError, fetch_json
from .feeds import fetch_xml

URLS = {
    'github': 'https://api.github.com/repos/langchain-ai/langgraph/releases/latest',
    'hacker-news': 'https://hacker-news.firebaseio.com/v0/topstories.json',
    'arxiv': 'https://rss.arxiv.org/rss/cs.AI',
}


def classify_scan(fetched: int, warnings: list[str], *, attempted: bool) -> dict:
    state = ('not-requested' if not attempted else 'failed' if fetched == 0 else
             'partial' if warnings else 'ok')
    return {'state': state, 'imported': fetched, 'warnings': len(warnings)}


def connectivity_diagnostic(*, http: bool = False) -> dict:
    checks = []
    for name, url in URLS.items():
        host = urlsplit(url).hostname
        try:
            socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        except OSError:
            checks.append({'source': name, 'host': host, 'status': 'dns-failure',
                           'detail': 'The current machine cannot resolve this public host.'})
            continue
        if not http:
            checks.append({'source': name, 'host': host, 'status': 'dns-ok',
                           'detail': 'DNS only; HTTPS not checked.'})
            continue
        try:
            data = fetch_xml(url) if name == 'arxiv' else fetch_json(url)
            good = bool(data)
            checks.append({'source': name, 'host': host, 'status': 'http-ok' if good else 'empty',
                           'detail': 'HTTP response parsed/received' if good else 'No content returned'})
        except (SourceError, ValueError) as exc:
            checks.append({'source': name, 'host': host, 'status': 'http-failure',
                           'detail': type(exc).__name__})
    dns_up = sum(x['status'] != 'dns-failure' for x in checks)
    return {
        'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'direct_network': 'blocked' if not dns_up else 'dns-resolves' if not http else
                          'http-verified' if all(x['status'] == 'http-ok' for x in checks) else 'degraded',
        'checks': checks,
        'remark': 'This probes local Python networking, not connected GitHub tools or cloud runners.',
    }
