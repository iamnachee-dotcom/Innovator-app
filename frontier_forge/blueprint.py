"""Restricted, data-only domain blueprints; generated applications use reviewed code."""
from __future__ import annotations
import re

# Built-in sector patterns make no assertion that any specific use case is validated.
SECTOR_FIELDS = {
    "AI": (("workflow", "Workflow or task", "text"), ("baseline_seconds", "Baseline time (seconds)", "number"), ("trial_seconds", "Trial time (seconds)", "number"), ("observation", "Observed result", "textarea")),
    "Robotics": (("assembly", "Module or subsystem", "text"), ("test_case", "Test performed", "text"), ("expected", "Expected result", "textarea"), ("observed", "Observed result", "textarea")),
    "Energy": (("site_reference", "Site or case label", "text"), ("power_kw", "Rated power (kW)", "number"), ("trial_date", "Observation date", "date"), ("measurement", "Measured result", "textarea")),
    "Biotech": (("specimen_reference", "Non-identifying specimen reference", "text"), ("method", "Research method", "text"), ("observation", "Observation", "textarea"), ("repeatability", "Replication notes", "textarea")),
    "Accessibility": (("page_reference", "Page or component", "text"), ("barrier", "Accessibility barrier", "textarea"), ("test_method", "Test method", "text"), ("outcome", "Observed outcome", "textarea")),
    "Web": (("page", "Website or feature", "text"), ("test", "Audit criterion", "text"), ("expected", "Expected behavior", "textarea"), ("actual", "Observed behavior", "textarea")),
    "Design": (("asset", "Design asset", "text"), ("variation", "Variation", "text"), ("reviewer_feedback", "Reviewer feedback", "textarea"), ("decision", "Decision", "text")),
    "Security": (("system", "System (non-sensitive label)", "text"), ("hypothesized_risk", "Hypothesized risk", "textarea"), ("control", "Proposed control", "textarea"), ("verification", "Defensive validation", "textarea")),
    "Agriculture": (("plot", "Plot or non-identifying location", "text"), ("crop", "Crop", "text"), ("observation", "Observation", "textarea"), ("action", "Action to test", "textarea")),
    "Other": (("workflow", "Workflow", "text"), ("problem", "Problem statement", "textarea"), ("baseline", "Current approach", "textarea"), ("trial", "Proposed test", "textarea")),
}
ALLOWED_FIELD_TYPES = frozenset(("text", "textarea", "number", "date"))


def validate_blueprint(blueprint: dict) -> dict:
    fields = blueprint.get("fields")
    if not isinstance(fields, list) or not 2 <= len(fields) <= 8:
        raise ValueError("Field count must be 2-8")
    keys = set()
    for f in fields:
        if not isinstance(f, dict) or not re.fullmatch(r"[a-z][a-z0-9_]{1,29}", str(f.get("key", ""))):
            raise ValueError("Invalid field key")
        if f["key"] in keys or f.get("type") not in ALLOWED_FIELD_TYPES:
            raise ValueError("Duplicate key or unsafe field type")
        if not isinstance(f.get("label"), str) or not 1 <= len(f["label"]) <= 100:
            raise ValueError("Invalid field label")
        keys.add(f["key"])
    return blueprint


class DomainBlueprintAgent:
    def run(self, record: dict) -> dict:
        sector = record.get("sector", "Other")
        if sector not in SECTOR_FIELDS:
            sector = "Other"
        return validate_blueprint({
            "kind": "restricted_schema_application",
            "source_record_id": record["uid"],
            "sector": sector,
            "title": f"{sector} Experiment Tracker",
            "status": "unvalidated prototype",
            "fields": [{"key": key, "label": label, "type": t, "required": True} for key, label, t in SECTOR_FIELDS[sector]],
            "capabilities": ["add structured records", "search records", "delete records", "offline storage", "export CSV", "export JSON", "import JSON"],
            "boundary": "The tracker does not infer scientific results or process confidential/personal data by default.",
            "execution": "reviewed template; no model-generated code executed",
        })
