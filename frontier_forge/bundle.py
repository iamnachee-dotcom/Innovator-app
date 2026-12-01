"""Approved composition of built-in modules. No code imports, shells or self-installation."""
from __future__ import annotations

from .skills_runtime import route_skills

ALLOWED_AGENTS = ("scout", "evidence", "opportunity", "research", "architect", "builder", "qa")


class AgentBundleFactory:
    def validate(self, descriptor: dict) -> dict:
        agents = descriptor.get("agents")
        if not isinstance(agents, list) or not agents or len(set(agents)) != len(agents) or any(a not in ALLOWED_AGENTS for a in agents):
            raise ValueError("Only unique built-in agent identifiers are allowed")
        return descriptor

    def for_opportunity(self, record: dict) -> dict:
        uid = str(record.get("uid", ""))
        return self.validate({
            "kind": "reviewed_declarative_agent_bundle",
            "id": f"forge_{uid[:12]}",
            "sector": str(record.get("sector", "Other")),
            "agents": list(ALLOWED_AGENTS),
            "review_gate": "required",
            "network_default": "disabled",
            "llm_default": "disabled",
            "generated_code_execution": "prohibited",
            "skill_policy": "proposals-only; never self-install",
            "execution_style": "sequential and bounded; skip costly optional stages without evidence of value",
            "suggested_instruction_skills": route_skills(str(record.get("title", ""))+" "+str(record.get("summary", ""))),
            "skills_loading": "metadata-first, selected-only; instructions never execute",
            "model_budget": {"optional_api_calls_per_run":1,"default_output_token_cap":450},
        })
