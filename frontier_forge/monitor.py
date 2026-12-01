"""Opt-in, local-running technology monitor with dedupe and explicit bounded feeds."""
from __future__ import annotations
from datetime import datetime, timezone
from .agents import ScoutAgent, OpportunityAgent
from .sources import github_releases, hacker_news
from .feeds import arxiv_signals, youtube_signals
from .storage import Store
from .health import classify_scan
from .efficiency import PUBLIC_CACHE


def public_signals(*, repos: int = 7, hn: int = 8, arxiv: int = 2, channels: list[str] | None = None):
    if not 0 <= repos <= 7 or not 0 <= hn <= 30 or not 0 <= arxiv <= 4 or len(channels or []) > 10:
        raise ValueError("Source counts exceeded safe bounds")
    records, warnings = [], []
    for source, options in (
        (github_releases, {"max_repos": repos}),
        (hacker_news, {"max_stories": hn}),
        (arxiv_signals, {"max_feeds": arxiv}),
        (youtube_signals, {"channels": channels or []}),
    ):
        # Zero explicitly means zero requests.
        enabled = options.get("max_repos", options.get("max_stories", options.get("max_feeds", options.get("channels"))))
        if not enabled:
            continue
        items, errors = source(**options)
        records.extend(items)
        warnings.extend(errors)
    return records, warnings


class Monitor:
    def __init__(self, store: Store, *, fetcher=None):
        self.store = store
        self.fetcher = fetcher or public_signals

    def scan_once(self, *, repos: int = 7, hn: int = 8, arxiv: int = 2, channels: list[str] | None = None) -> dict:
        cache_before=PUBLIC_CACHE.stats()
        records, warnings = self.fetcher(repos=repos, hn=hn, arxiv=arxiv, channels=channels or [])
        cache_after=PUBLIC_CACHE.stats()
        distinct = ScoutAgent().run(records)
        new_ids = []
        ranker = OpportunityAgent()
        for d in distinct:
            if not self.store.get(d.uid):
                new_ids.append(d.uid)
            self.store.upsert(ranker.run(d))
        report = classify_scan(len(distinct), warnings, attempted=bool(repos or hn or arxiv or channels))
        self.store.save_feed_report('monitor', report)
        return {
            "scanned_at_utc": datetime.now(timezone.utc).isoformat(),
            "fetched": len(distinct), "new": len(new_ids),
            "new_ids": new_ids, "source_warnings": warnings,
            "health": report,
            "connection_usage": {
                "cache_hits":cache_after["cache_hits"]-cache_before["cache_hits"],
                "network_requests":cache_after["network_requests"]-cache_before["network_requests"],
                "note":"Same-process counters; cached data is not newly checked live."},
        }
