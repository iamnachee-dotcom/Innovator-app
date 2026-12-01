"""Read-only public discovery adapters with bounded HTTP requests."""
from __future__ import annotations
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import re
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from typing import Any
from .models import Discovery
from .efficiency import PUBLIC_CACHE

# A diverse starter watchlist. Change only with trusted repository names.
REPOSITORIES: tuple[tuple[str, str], ...] = (
    ("langchain-ai/langgraph", "AI"),
    ("ros2/ros2", "Robotics"),
    ("PyPSA/PyPSA", "Energy"),
    ("scverse/scanpy", "Biotech"),
    ("nvaccess/nvda", "Accessibility"),
    ("microsoft/playwright", "Web"),
    ("GrapesJS/grapesjs", "Design"),
)
REPO_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]{1,80}/[a-zA-Z0-9_.-]{1,100}$")
MAX_RESPONSE = 1_000_000


class SourceError(RuntimeError):
    pass


def fetch_json(url: str, *, timeout: float = 8.0) -> Any:
    """Only source adapter constants should be passed here, never arbitrary feed URLs."""
    def network_bytes() -> bytes:
        req = Request(url, headers={"User-Agent": "FrontierForge/0.6 (research prototype)",
                                    "Accept": "application/vnd.github+json, application/json"})
        with urlopen(req, timeout=timeout) as response:
            if response.status != 200:
                raise SourceError(f"HTTP {response.status}")
            if response.url and urlsplit(response.url).hostname not in ("api.github.com", "hacker-news.firebaseio.com"):
                raise SourceError("HTTP redirect outside allowlisted hosts")
            payload = response.read(MAX_RESPONSE + 1)
            if len(payload) > MAX_RESPONSE:
                raise SourceError("Response exceeded maximum size")
            # Validate BEFORE caching. Malformed JSON must not become a durable error.
            json.loads(payload.decode('utf-8'))
            return payload
    try:
        # Cache only fixed public GitHub/HN endpoints, never private tokens or Gemini.
        # A fresh local cache hit saves a network call; expired entries are refetched.
        payload = PUBLIC_CACHE.fetch(url, network_bytes)
        return json.loads(payload.decode('utf-8'))
    except (HTTPError, URLError, TimeoutError, UnicodeError, ValueError, OSError) as exc:
        raise SourceError(f"Unable to fetch source: {type(exc).__name__}") from exc


def stable_id(source: str, url: str) -> str:
    return hashlib.sha256(f"{source}:{url}".encode()).hexdigest()[:20]


def truncate(value: Any, length: int = 420) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:length]


def parse_release(repo: str, sector: str, data: dict) -> Discovery:
    url = str(data.get("html_url", ""))
    if not url.startswith("https://github.com/"):
        raise SourceError("Release did not supply an expected GitHub URL")
    title = truncate(data.get("name") or data.get("tag_name") or repo, 160)
    return Discovery(
        uid=stable_id("github-release", url), title=f"{repo}: {title}",
        source="github-release", source_url=url,
        published_at=str(data.get("published_at") or ""),
        summary=truncate(data.get("body") or "No release notes provided."),
        sector=sector,
        metrics={"repo": repo, "tag": truncate(data.get("tag_name"), 60)},
    )


def github_releases(*, max_repos: int = 7) -> tuple[list[Discovery], list[str]]:
    """Bounded, parallel release lookup; preserves deterministic watchlist order."""
    watchlist = REPOSITORIES[:max(0, min(len(REPOSITORIES), max_repos))]
    def retrieve(entry: tuple[str, str]) -> tuple[Discovery | None, str | None]:
        repo, sector = entry
        if not REPO_PATTERN.fullmatch(repo):
            return None, f"Skipped invalid repository identifier: {repo}"
        try:
            data = fetch_json(f"https://api.github.com/repos/{repo}/releases/latest")
            if not isinstance(data, dict):
                raise SourceError("Unexpected response shape")
            return parse_release(repo, sector, data), None
        except SourceError as exc:
            return None, f"GitHub {repo}: {exc}"
    if not watchlist:
        return [], []
    with ThreadPoolExecutor(max_workers=min(4, len(watchlist))) as pool:
        results = list(pool.map(retrieve, watchlist))
    return [d for d, _ in results if d is not None], [e for _, e in results if e is not None]


SECTOR_KEYWORDS = {
    "AI": ("ai ", "llm", "agent", "language model", "inference", "machine learning"),
    "Robotics": ("robot", "autonomous", "drone", "actuator", "sensor"),
    "Energy": ("energy", "solar", "battery", "grid", "renewable"),
    "Biotech": ("genomic", "protein", "biotech", "biology", "clinical"),
    "Accessibility": ("accessib", "caption", "screen reader", "assistive"),
    "Web": ("browser", "website", "web app", "web framework", "javascript"),
    "Security": ("security", "vulnerability", "cyber", "encryption", "privacy"),
    "Agriculture": ("crop", "agriculture", "farming", "soil", "harvest"),
}


def classify_sector(title: str, summary: str) -> str:
    content = f" {title} {summary} ".lower()
    matches = [(sum(phrase in content for phrase in words), category)
               for category, words in SECTOR_KEYWORDS.items()]
    score, category = max(matches, default=(0, "Other"))
    return category if score else "Other"


def parse_hn_item(data: dict) -> Discovery | None:
    if not isinstance(data, dict) or data.get("type") != "story" or data.get("deleted") or data.get("dead"):
        return None
    item_id = data.get("id")
    if not isinstance(item_id, int) or item_id <= 0:
        return None
    title = truncate(data.get("title"), 170)
    if not title:
        return None
    hn_url = f"https://news.ycombinator.com/item?id={item_id}"
    timestamp = data.get("time", 0)
    try:
        published = datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat() if isinstance(timestamp, int) and timestamp >= 0 else ""
    except (ValueError, OverflowError, OSError):
        published = ""
    external = data.get("url")
    if not isinstance(external, str) or not external.startswith(("https://", "http://")):
        external = ""
    summary = f"HN discussion; external reference: {external}" if external else "HN discussion; no external link"
    try:
        points = max(0, int(data.get("score") or 0))
    except (ValueError, TypeError, OverflowError):
        points = 0
    return Discovery(uid=stable_id("hacker-news", hn_url), title=title,
                     source="hacker-news", source_url=hn_url, published_at=published,
                     summary=summary, sector=classify_sector(title, summary),
                     metrics={"points": points, "external_url": external})


def hacker_news(*, max_stories: int = 12) -> tuple[list[Discovery], list[str]]:
    entries, errors = [], []
    try:
        ids = fetch_json("https://hacker-news.firebaseio.com/v0/topstories.json")
        if not isinstance(ids, list):
            raise SourceError("Unexpected top-stories response")
        story_ids = [x for x in ids[:max(0, min(30, max_stories))] if type(x) is int and x > 0]
        def retrieve(story_id: int) -> tuple[Discovery | None, str | None]:
            try:
                item = fetch_json(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json")
                return parse_hn_item(item), None
            except SourceError as exc:
                return None, f"HN item {story_id}: {exc}"
        if story_ids:
            with ThreadPoolExecutor(max_workers=min(6, len(story_ids))) as pool:
                results = list(pool.map(retrieve, story_ids))
            entries.extend(record for record, error in results if record is not None)
            errors.extend(error for record, error in results if error is not None)
    except SourceError as exc:
        errors.append(f"HN top stories: {exc}")
    return entries, errors


def demo_discoveries(path: str) -> list[Discovery]:
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    output = []
    for item in data:
        output.append(Discovery(**{**item, "is_demo": True, "uid": stable_id("demo", item["source_url"])}))
    return output
