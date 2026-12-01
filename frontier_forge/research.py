"""Evidence-aware bounded research: potential GitHub alternatives, not verified competitors."""
from __future__ import annotations
import re
from datetime import datetime, timezone
from urllib.parse import quote, urlparse
from .sources import SourceError, fetch_json

_STOP = frozenset("open source release releases a an the new tool tools framework library for with to in on of and version from github".split())


def research_query(record: dict) -> str:
    """Make a small search expression, not an executable GitHub qualifier or user URL."""
    title = str(record.get("title", "")).split(":", 1)[-1]
    words = [w.lower() for w in re.findall(r"[a-zA-Z][a-zA-Z0-9-]{1,28}", title) if w.lower() not in _STOP]
    return " ".join(words[:4]) or "technology"


def parse_repo_candidates(data: object, *, max_results: int = 5) -> list[dict]:
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise SourceError("Unexpected GitHub search response format")
    results = []
    for raw in data["items"][:max_results * 3]:
        if not isinstance(raw, dict):
            continue
        name, url = raw.get("full_name"), raw.get("html_url")
        if not isinstance(name, str) or not re.fullmatch(r"[\w.\-]+/[\w.\-]+", name):
            continue
        if not isinstance(url, str) or url != f"https://github.com/{name}":
            continue
        reported_license = raw.get("license") or {}
        if not isinstance(reported_license, dict):
            reported_license = {}
        stars = raw.get("stargazers_count", 0)
        results.append({
            "name": name,
            "url": url,
            "description": str(raw.get("description") or "")[:500],
            "stars_reported": max(0, min(stars, 100000000)) if type(stars) is int else 0,
            "license_reported": str(reported_license.get("spdx_id") or "UNKNOWN")[:50],
            "relation": "unverified candidate",
            "warning": "Search relevance, product competition, licensing, and functionality are NOT verified.",
        })
        if len(results) == max_results:
            break
    return results


class ResearchAgent:
    """Conducts offline evidence audit or one bounded read-only public query."""
    def __init__(self, *, fetcher=None):
        self.fetcher = fetcher

    def run(self, record: dict, *, live: bool = False) -> dict:
        if not re.fullmatch(r"[a-f0-9]{20}", str(record.get("uid", ""))):
            raise ValueError("Bad source record ID")
        source_url = str(record.get("source_url", ""))
        parsed = urlparse(source_url)
        if record.get("source") == "user-idea" and not source_url:
            pass  # User-authored ideas have no fabricated external source URL.
        elif parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("Source must have a public HTTP(S) reference")
        result = {
            "source_record_id": record["uid"],
            "source_url": source_url,
            "source_type": str(record.get("source", "unknown")),
            "is_demo": bool(record.get("is_demo")),
            "mode": "public-api" if live else "offline",
            "researched_at_utc": datetime.now(timezone.utc).isoformat(),
            "query": None,
            "candidates": [],
            "findings": [
                {"claim": "A source record exists in the local database", "basis": "local import only", "verified": True},
                {"claim": "The upstream technology works as described", "basis": "not tested", "verified": False},
                {"claim": "Prospective customer need and willingness to pay", "basis": "not interviewed", "verified": False},
            ],
            "limitations": [
                "Market need, novelty, competitor status and source accuracy are not verified.",
                "Software licenses and dependencies require separate human verification.",
            ],
            "network_error": None,
        }
        if record.get("source") == "user-idea":
            result["limitations"].append("User-originated hypothesis; no independent public source or authenticated provenance was supplied.")
            result["findings"][0]["claim"] = "A user-authored idea is in the local database"
            result["mode"] = "owner-draft-offline"
            result["source_url"] = ""
            return result
        if result["is_demo"]:
            result["limitations"].append("FICTIONAL demonstration data; no external invention exists by implication.")
            # Never chase imaginary examples through live search.
            return result
        if live and record.get("source") != "user-idea":
            query = research_query(record)
            result["query"] = query
            url = f"https://api.github.com/search/repositories?q={quote(query)}&sort=stars&order=desc&per_page=5"
            try:
                data = (self.fetcher or fetch_json)(url)
                result["candidates"] = parse_repo_candidates(data)
            except (SourceError, TypeError, ValueError) as exc:
                result["network_error"] = f"Public GitHub search unavailable: {type(exc).__name__}"
                result["limitations"].append("Live competitor-candidate retrieval failed; offline research only.")
        return result
