"""Bounded import of an explicitly untrusted GitHub-connector release snapshot.

The connected service can read GitHub when this local machine cannot resolve DNS.
Import is a *transport workaround*, not cryptographic proof of GitHub provenance.
"""
from __future__ import annotations
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, unquote
from .models import Discovery
from .sources import REPOSITORIES, SourceError, parse_release, truncate
from .agents import ScoutAgent, OpportunityAgent
from .storage import Store

MAX_SNAPSHOT_BYTES = 1_000_000
MAX_RELEASES = 30
CAPTURE_METHOD = 'connected-github-tool'


class SnapshotError(ValueError):
    """Snapshot violates source-boundary policy."""


def parse_snapshot(snapshot: object) -> list[Discovery]:
    if not isinstance(snapshot, dict) or snapshot.get('schema_version') != 1 or snapshot.get('capture_method') != CAPTURE_METHOD:
        raise SnapshotError('Unsupported snapshot schema or capture method')
    captured = snapshot.get('captured_at_utc')
    if not isinstance(captured, str) or len(captured) > 40:
        raise SnapshotError('Missing or invalid snapshot capture timestamp')
    try:
        datetime.fromisoformat(captured.replace('Z', '+00:00'))
    except ValueError as exc:
        raise SnapshotError('Invalid timestamp') from exc
    releases = snapshot.get('releases')
    if not isinstance(releases, list) or not 1 <= len(releases) <= MAX_RELEASES:
        raise SnapshotError('Snapshot must contain 1-30 releases')
    expected = dict(REPOSITORIES)
    output, seen = [], set()
    for item in releases:
        if not isinstance(item, dict):
            raise SnapshotError('Release entry must be a JSON object')
        repo, sector, release = item.get('repo'), item.get('sector'), item.get('release')
        if not isinstance(repo, str) or expected.get(repo) != sector or not isinstance(release, dict):
            raise SnapshotError('Repository/sector not in configured watchlist')
        url = release.get('html_url')
        if not isinstance(url, str) or len(url) > 550:
            raise SnapshotError('Malformed release URL')
        parsed = urlsplit(url)
        prefix = f'/{repo}/releases/tag/'
        tag_path = parsed.path[len(prefix):] if parsed.path.startswith(prefix) else ''
        tag_segments = unquote(tag_path).split('/')
        if (parsed.scheme != 'https' or parsed.netloc != 'github.com' or
                not parsed.path.startswith(prefix) or not tag_path or "/" in tag_path or
                any(seg in (".", "..", "") for seg in tag_segments) or
                parsed.username or parsed.password or parsed.query or parsed.fragment):
            raise SnapshotError('Release URL does not match configured repository')
        if url in seen:
            raise SnapshotError('Duplicate release URL in snapshot')
        seen.add(url)
        if len(str(release.get('body') or '')) > 15000:
            raise SnapshotError('Release notes exceed bounded import limit')
        normalized = {key: release.get(key) for key in ('html_url', 'name', 'tag_name', 'published_at', 'body')}
        try:
            record = parse_release(repo, sector, normalized)
        except SourceError as exc:
            raise SnapshotError('Invalid release record') from exc
        record = Discovery(**{**record.__dict__, 'metrics': {
            **record.metrics,
            'ingest_transport': 'user-supplied connector snapshot',
            'snapshot_captured_at_utc': captured,
            'snapshot_authenticity': 'not cryptographically verified',
        }})
        output.append(record)
    return output


def import_snapshot(path: str | Path, store: Store) -> dict:
    file = Path(path)
    if file.stat().st_size > MAX_SNAPSHOT_BYTES:
        raise SnapshotError('Snapshot exceeds 1 MB maximum')
    raw = file.read_bytes()
    if len(raw) > MAX_SNAPSHOT_BYTES:
        raise SnapshotError('Snapshot exceeds 1 MB maximum')
    try:
        payload = json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise SnapshotError('Snapshot is not valid UTF-8 JSON') from exc
    records = ScoutAgent().run(parse_snapshot(payload))
    new_ids = []
    for item in records:
        if store.get(item.uid) is None:
            new_ids.append(item.uid)
        store.upsert(OpportunityAgent().run(item))
    store.save_feed_report('connector-import', {'state':'ok', 'imported':len(records), 'warnings':0, 'snapshot_sha256':hashlib.sha256(raw).hexdigest()})
    return {'fetched': len(records), 'new': len(new_ids), 'new_ids': new_ids,
            'file_sha256': hashlib.sha256(raw).hexdigest(),
            'transport': 'user-supplied connector snapshot',
            'note': 'Snapshot URL/shape validated; origin/authenticity of JSON is not cryptographically verified.'}
