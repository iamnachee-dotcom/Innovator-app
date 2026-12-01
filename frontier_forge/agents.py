"""Deterministic, inspectable agent stages. No unattended code execution."""
from __future__ import annotations
from collections.abc import Iterable
from .models import Assessment, Discovery

KEYWORDS = ("open source", "tool", "library", "framework", "release", "agent", "api", "dataset", "robot")
HARDWARE_REGULATED = ("medical device", "clinical trial", "human testing", "satellite", "nuclear reactor", "drug discovery")
SECTOR_USER = {
    "AI": "independent developers and small AI teams",
    "Robotics": "robotics labs and hardware prototyping teams",
    "Energy": "community energy groups and energy analysts",
    "Biotech": "researchers and bioinformatics teams",
    "Accessibility": "accessibility developers and assistive-technology users",
    "Web": "small businesses and web developers",
    "Design": "designers and web studios",
    "Security": "small engineering teams concerned with security",
    "Agriculture": "agricultural researchers and growers",
    "Other": "teams researching practical technology adoption",
}


class ScoutAgent:
    """Deduplicate records by stable identity and preserve source references."""
    def run(self, records: Iterable[Discovery]) -> list[Discovery]:
        return list({d.uid: d for d in records}.values())


class EvidenceAgent:
    """Tag what has and has not actually been established."""
    def run(self, discovery: Discovery) -> tuple[int, tuple[str, ...]]:
        if discovery.is_demo:
            return 0, ("DEMO RECORD: no real-world source has been verified.",
                       "Validate provenance and existence before using as evidence.")
        if discovery.source == "user-idea":
            return 0, ("OWNER IDEA: the concept and proposed need are user-reported, not independently corroborated.",
                       "Collect primary evidence and baseline measurements before making claims.")
        if discovery.source == "github-release":
            return 3, ("Release metadata is a primary publication, not proof of correctness.",
                       "Repository license and dependency licenses are not verified.")
        return 1, ("A community link is not independent technical verification.",
                   "Verify the original material, authorship, license, and competing products.")


class OpportunityAgent:
    """Conservative triage score: attention priority, not a prediction of profit."""
    def __init__(self, evidence_agent: EvidenceAgent | None = None):
        self.evidence_agent = evidence_agent or EvidenceAgent()

    def run(self, discovery: Discovery) -> Assessment:
        evidence, risks = self.evidence_agent.run(discovery)
        content = f"{discovery.title} {discovery.summary}".lower()
        useful_signals = sum(k in content for k in KEYWORDS)
        feasibility = 2 if any(k in content for k in HARDWARE_REGULATED) else (4 if discovery.source == "github-release" else 3)
        traction = min(2, int(discovery.metrics.get("points", 0)) // 100) if discovery.source == "hacker-news" else 0
        # Maximum 100; weighting makes provenance visible without asserting market demand.
        score = min(100, 12 + feasibility * 10 + evidence * 9 + min(4, useful_signals) * 4 + traction * 2)
        reasons = (
            f"Feasibility triage: {feasibility}/5 based on rough implementation complexity.",
            f"Evidence grade: {evidence}/5; no independent replication performed.",
            f"Technology keywords: {useful_signals}; HN attention proxy: {traction}.",
            "Score only prioritizes manual review; it is not novelty, demand, or ROI validation.",
        )
        subject = discovery.title.split(":", 1)[-1].strip()
        hypothesis = f"Investigate whether a narrowly scoped workflow using '{subject[:95]}' saves measurable time for {SECTOR_USER.get(discovery.sector, SECTOR_USER['Other'])}."
        return Assessment(discovery=discovery, score=score, feasibility=feasibility,
                          evidence_strength=evidence, rationale=reasons, risks=risks,
                          hypothesis=hypothesis,
                          target_user=SECTOR_USER.get(discovery.sector, SECTOR_USER["Other"]))


class ArchitectAgent:
    """Produces the hypothesis and bounded, practical architecture components."""
    def run(self, opportunity: Assessment) -> dict:
        return {
            "goal": opportunity.hypothesis,
            "audience": opportunity.target_user,
            "components": ["responsive static experiment page", "local browser-only hypothesis checklist", "manual feedback collection"],
            "acceptance_criteria": [
                "Page loads without server-side dependencies",
                "Evidence link is visible and clearly labeled",
                "All hypotheses are labeled unverified",
                "No secret keys or external scripts embedded",
                "Owner can record a validation checklist locally",
            ],
            "questions": [
                "What specific problem does the target user report?",
                "Which competing solutions already solve it?",
                "Does the upstream software allow commercial reuse?",
                "Can a minimal workflow be demonstrated without paid dependencies?",
                "What result would falsify the business hypothesis?",
            ],
        }


class ReviewAgent:
    """Gate: only explicitly approved records can be built."""
    def assert_approved(self, record: dict) -> None:
        if record["status"] not in ("approved", "built"):
            raise PermissionError("Human approval is required before building a prototype.")
