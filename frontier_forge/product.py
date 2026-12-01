"""Reviewed static code template for a real offline-first research workbench."""
from __future__ import annotations
import json
from html import escape
from importlib.resources import files
from urllib.parse import urlsplit


def render_workbench(record: dict, research: dict, plan: dict) -> str:
    if research.get("candidates") is None or plan.get("acceptance_tests") is None:
        raise ValueError("Incomplete validated input")
    safe_url = record.get("source_url", "")
    parsed = urlsplit(safe_url)
    if parsed.scheme not in ("https", "http") or not parsed.hostname:
        safe_url = ""
    seed = {
        "uid": str(record["uid"]),
        "title": str(record["title"])[:250],
        "sector": str(record["sector"])[:90],
        "summary": str(record["summary"])[:2000],
        "hypothesis": str(record.get("hypothesis") or "")[:600],
        "source_url": safe_url,
        "is_demo": bool(record.get("is_demo")),
        "research": {"candidates": research["candidates"][:10]},
        "plan": {"acceptance_tests": plan["acceptance_tests"][:30], "open_questions": plan.get("open_questions", [])[:20]},
    }
    # Escape HTML-breaking syntax inside the JSON script tag. No untrusted text is interpreted as HTML.
    embedded = json.dumps(seed, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = files("frontier_forge").joinpath("templates/workbench.html").read_text(encoding="utf-8")
    return template.replace("{{DATA}}", embedded).replace("{{TITLE}}", escape(seed["title"][:80], quote=True))
