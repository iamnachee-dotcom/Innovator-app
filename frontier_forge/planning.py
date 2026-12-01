"""Buildable scope and falsification-first tests from evidence, not fictional certainty."""
from __future__ import annotations


class ProductPlanner:
    def run(self, record: dict, research: dict) -> dict:
        if research.get("source_record_id") != record.get("uid"):
            raise ValueError("Cannot plan from evidence for a different source")
        audience = str(record.get("target_user", "specialists"))
        return {
            "source_record_id": record["uid"],
            "product_type": "local-first opportunity-validation workbench",
            "status": "hypothesis, not a verified product-market fit",
            "goal": str(record.get("hypothesis", "Validate a practical workflow")),
            "audience_hypothesis": audience,
            "requirements": [
                "Show original source and unverified research with links",
                "Allow user-authored problem statements, experiments, tasks and findings",
                "Record candidate alternatives without mislabeling them as confirmed competitors",
                "Persist user-entered information locally without an account",
                "Export and import work for independent review and backup",
                "Operate offline with no API key, external JavaScript, or paid dependencies",
            ],
            "acceptance_tests": [
                "The static HTML app opens without hosting or an API key",
                "A user can add, complete, and remove validation tasks",
                "Research notes survive reload where browser storage is available",
                "User can export and re-import valid project data",
                "Untrusted titles and source text are rendered without executing script",
                "No API key, paywall or remote script is required for core functionality",
            ],
            "open_questions": [
                "Which 3 independent alternatives solve the same customer problem?",
                "What do the upstream source code license and dependencies permit commercially?",
                "What is the measurable baseline for usefulness, speed or quality?",
                "Do 5 prospective users independently describe this unmet need?",
                "Can the idea be falsified in a small, measurable pilot?",
            ],
            "validation_targets": {"customer_interviews": 5, "alternatives_reviewed": 3, "measured_trials": 1},
            "non_goals": [
                "Automated software installation or unsandboxed execution of model-generated code",
                "Proof of originality, scientific discovery, demand or profitability",
                "Publishing to a public network or any paid deployment",
                "Autonomous access to social networks, customer accounts or secrets",
            ],
            "cost_model": {
                "required_external_services": 0,
                "required_api_key": False,
                "device_and_electricity_cost": "Not included; requires existing local device",
                "optional_research": "Public APIs subject to rate limits",
                "optional_ai": "Gemini requires manually supplied key, model and eligible usage quota",
            },
            "evidence_snapshot": {"source_url": research["source_url"], "candidate_count": len(research["candidates"]), "mode": research["mode"]},
        }
