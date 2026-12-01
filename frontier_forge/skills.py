"""Declarative, review-only skill registry and proposal generator.

Skill JSON is treated as data: this module NEVER imports or runs source-defined code.
"""
from __future__ import annotations
import json
import re
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent / "skills_registry"


def registered_skills(root: Path | None = None) -> list[dict]:
    root = root or SKILL_ROOT
    results = []
    for path in sorted(root.glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if document.get("kind") != "declarative_skill" or not re.fullmatch(r"[a-z0-9_]{3,60}", str(document.get("id", ""))):
            raise ValueError(f"Invalid declarative skill: {path.name}")
        results.append(document)
    return results


def propose_skill(record: dict) -> dict:
    """Create reviewable metadata only; no new tools are installed or executed."""
    if record["status"] not in ("approved", "built"):
        raise PermissionError("Only approved opportunities can suggest a skill")
    safe_sector = re.sub(r"[^a-z0-9]+", "_", record["sector"].lower()).strip("_")[:25] or "general"
    return {
        "id": f"validate_{safe_sector}_{record['uid'][:8]}",
        "version": "0.1-proposal",
        "kind": "declarative_skill_proposal",
        "title": f"Validate: {record['title'][:120]}",
        "purpose": record["hypothesis"],
        "upstream_record": record["uid"],
        "review_required": True,
        "installed": False,
        "executable_code": False,
        "steps": [
            "Identify three direct competitor alternatives and cite them",
            "Interview five target users or document why inaccessible",
            "Run a bounded no-cost prototype experiment with a measurable acceptance criterion",
            "Record counterevidence and decide whether to continue or abandon",
        ],
        "success_metric": "At least one measured workflow improvement over an explicit baseline",
        "restrictions": ["No auto-execution", "No access to secrets", "No paid API use without approval"],
    }
