"""Typed records. Scores are triage heuristics, not facts about a market."""
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Discovery:
    uid: str
    title: str
    source: str
    source_url: str
    published_at: str
    summary: str
    sector: str = "Other"
    is_demo: bool = False
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Assessment:
    discovery: Discovery
    score: int
    feasibility: int
    evidence_strength: int
    rationale: tuple[str, ...]
    risks: tuple[str, ...]
    hypothesis: str
    target_user: str
    status: str = "new"
