"""Bounded public arXiv and YouTube RSS/Atom *lead* adapters, no account access."""
from __future__ import annotations
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
from .models import Discovery
from .efficiency import PUBLIC_CACHE
from .sources import SourceError, stable_id, truncate

ARXIV_FEEDS = (
    ("cs.AI", "AI"),
    ("cs.RO", "Robotics"),
    ("q-bio.QM", "Biotech"),
    ("cs.HC", "Accessibility"),
)
CHANNEL = re.compile(r"^UC[a-zA-Z0-9_-]{22}$")
ATOM = "{http://www.w3.org/2005/Atom}"
MAX_BYTES = 500000


def fetch_xml(url: str) -> bytes:
    hostname = urlsplit(url).hostname
    if hostname not in ("rss.arxiv.org", "www.youtube.com") or not url.startswith("https://"):
        raise SourceError("Feed host is not allowlisted")
    def fetch_uncached() -> bytes:
        request = Request(url, headers={"User-Agent": "FrontierForge/0.6 (personal research)", "Accept": "application/xml, application/rss+xml, application/atom+xml"})
        with urlopen(request, timeout=9) as response:
            if response.status != 200 or urlsplit(response.url).hostname not in ("rss.arxiv.org", "www.youtube.com"):
                raise SourceError("Unexpected feed response origin")
            raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise SourceError("Feed too large")
            try:
                ET.fromstring(raw)
            except ET.ParseError as exc:
                raise SourceError("Malformed XML feed") from exc
            return raw
    try:
        # Only exact predefined public feed URL shapes are cached; no account API.
        return PUBLIC_CACHE.fetch(url, fetch_uncached)
    except (OSError, URLError, HTTPError, TimeoutError, ValueError) as exc:
        raise SourceError("Feed unavailable: " + type(exc).__name__) from exc


def parse_feed(raw: bytes, *, source: str, sector: str, limit: int = 5) -> list[Discovery]:
    if len(raw) > MAX_BYTES:
        raise SourceError("Feed too large")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise SourceError("Malformed XML feed") from exc
    rows = root.findall(".//item") if source == "arxiv" else root.findall(f".//{ATOM}entry")
    entries = []
    for item in rows[:min(20, max(0, limit))]:
        if source == "arxiv":
            title, link = item.findtext("title", ""), item.findtext("link", "")
            published, summary = item.findtext("pubDate", ""), item.findtext("description", "")
        else:
            title = item.findtext(f"{ATOM}title", "")
            link_node = next((x for x in item.findall(f"{ATOM}link") if x.attrib.get("rel", "alternate") == "alternate"), None)
            link = link_node.attrib.get("href", "") if link_node is not None else ""
            published, summary = item.findtext(f"{ATOM}published", ""), item.findtext(f"{ATOM}summary", "")
        parsed = urlsplit(link.strip())
        host = parsed.hostname or ""
        if parsed.scheme != "https" or host not in ({"arxiv.org", "www.arxiv.org"} if source == "arxiv" else {"www.youtube.com", "youtube.com"}):
            continue
        if not title or len(link) > 500:
            continue
        entries.append(Discovery(
            uid=stable_id(source, link), title=truncate(title, 170), source=source,
            source_url=link, published_at=truncate(published, 110),
            summary=truncate(summary, 360), sector=sector,
            metrics={"publication_type": "preprint lead" if source == "arxiv" else "creator upload lead"},
        ))
    return entries


def arxiv_signals(*, max_feeds: int = 2, limit: int = 5) -> tuple[list[Discovery], list[str]]:
    entries, errors = [], []
    for area, sector in ARXIV_FEEDS[:max(0, min(4, max_feeds))]:
        try:
            entries.extend(parse_feed(fetch_xml(f"https://rss.arxiv.org/rss/{area}"), source="arxiv", sector=sector, limit=limit))
        except SourceError as exc:
            errors.append(f"arXiv {area}: {exc}")
    return entries, errors


def youtube_signals(channels: list[str], *, limit: int = 3) -> tuple[list[Discovery], list[str]]:
    entries, errors = [], []
    for channel_id in channels[:10]:
        if not CHANNEL.fullmatch(channel_id):
            errors.append("Invalid YouTube channel ID skipped")
            continue
        try:
            entries.extend(parse_feed(fetch_xml(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"), source="youtube-feed", sector="AI", limit=limit))
        except SourceError as exc:
            errors.append(f"YouTube {channel_id[:6]}...: {exc}")
    return entries, errors
