"""Artifact verifier. This intentionally does not execute generated arbitrary code."""
from __future__ import annotations
import json
from pathlib import Path

REQUIRED = ("index.html", "validation_notebook.html", "BRIEF.md", "PRODUCT_PLAN.json", "RESEARCH.json", "AGENT_BUNDLE.json", "SKILL_PROPOSAL.json", "source_record.json", "domain_app.html", "DOMAIN_BLUEPRINT.json", "pilot_site.html", "EVIDENCE.json", "EVALUATION.json", "DISTRIBUTION_KIT.json", "BUILD_AUDIT.json", "SKILL_EVALUATION.json", "CODE_PROJECT_REPORT.json")


def verify_artifacts(directory: str | Path, uid: str) -> dict:
    folder = Path(directory)
    checks = []
    for name in REQUIRED:
        checks.append({"name": f"exists:{name}", "passed": (folder / name).is_file()})
    if not all(c["passed"] for c in checks):
        return {"result": "fail", "checks": checks, "note": "Missing required product files."}
    try:
        html = (folder / "index.html").read_text(encoding="utf-8")
        plan = json.loads((folder / "PRODUCT_PLAN.json").read_text(encoding="utf-8"))
        research = json.loads((folder / "RESEARCH.json").read_text(encoding="utf-8"))
        bundle = json.loads((folder / "AGENT_BUNDLE.json").read_text(encoding="utf-8"))
        skill = json.loads((folder / "SKILL_PROPOSAL.json").read_text(encoding="utf-8"))
        blueprint = json.loads((folder / "DOMAIN_BLUEPRINT.json").read_text(encoding="utf-8"))
        domain_html = (folder / "domain_app.html").read_text(encoding="utf-8")
        pilot_html = (folder / "pilot_site.html").read_text(encoding="utf-8")
        evidence = json.loads((folder / "EVIDENCE.json").read_text(encoding="utf-8"))
        evaluation = json.loads((folder / "EVALUATION.json").read_text(encoding="utf-8"))
        distribution = json.loads((folder / "DISTRIBUTION_KIT.json").read_text(encoding="utf-8"))
        build_audit = json.loads((folder / "BUILD_AUDIT.json").read_text(encoding="utf-8"))
        skill_eval = json.loads((folder / "SKILL_EVALUATION.json").read_text(encoding="utf-8"))
        code_report = json.loads((folder / "CODE_PROJECT_REPORT.json").read_text(encoding="utf-8"))
        from .code_factory import verify_reviewed_project
        code_path = folder / "code_project"
        code_integrity = verify_reviewed_project(code_path)
        spec = json.loads((code_path / "app_spec.json").read_text(encoding="utf-8"))
        fields_expected = [{"key": f["key"], "label": f["label"], "type": f["type"],
                            "required": f.get("required", True)} for f in blueprint["fields"]]
        code_functional = json.loads((code_path / "CODE_TEST_REPORT.json").read_text(encoding="utf-8"))
        audited_names = {"index.html", "domain_app.html", "pilot_site.html", "PRODUCT_PLAN.json", "RESEARCH.json", "DOMAIN_BLUEPRINT.json"}
        hashes = build_audit.get("file_sha256", {})
        audit_integrity = (isinstance(hashes, dict) and set(hashes) == audited_names and
                           all(isinstance(h, str) and len(h) == 64 and
                               __import__('hashlib').sha256((folder / fname).read_bytes()).hexdigest() == h
                               for fname, h in hashes.items()))
        checks.extend([
            {"name": "html:standalone", "passed": all(x in html for x in ('id="tasks"', 'id="notes"', 'id="add-task"', 'id="export-json"', 'id="import-json"'))},
            {"name": "html:no-external-js", "passed": "<script src=" not in html.lower() and "<iframe" not in html.lower()},
            {"name": "source:correct-id", "passed": plan.get("source_record_id") == research.get("source_record_id") == uid},
            {"name": "approval:required", "passed": bundle.get("review_gate") == "required"},
            {"name": "generated-skill:review-only", "passed": skill.get("installed") is False and skill.get("executable_code") is False},
            {"name": "plan:acceptance-tests", "passed": bool(plan.get("acceptance_tests"))},
            {"name": "domain:source-id", "passed": blueprint.get("source_record_id") == uid},
            {"name": "domain:fields", "passed": bool(blueprint.get("fields"))},
            {"name": "domain:functional-ui", "passed": all(x in domain_html for x in ('id="add-entry"', 'id="export-entries"', 'id="import-entries"', 'id="rows"'))},
            {"name": "domain:offline-assets", "passed": "<script src=" not in domain_html.lower() and "<iframe" not in domain_html.lower()},
            {"name": "pilot:interactive-and-honest", "passed": 'id="download-brief"' in pilot_html and 'experimental concept' in pilot_html.lower()},
            {"name": "pilot:no-external-js", "passed": "<script src=" not in pilot_html.lower() and "<iframe" not in pilot_html.lower()},
            {"name": "evidence:matching-source", "passed": evidence.get("uid") == uid and not evidence.get("independently_verified")},
            {"name": "evaluation:matching-source", "passed": evaluation.get("uid") == uid},
            {"name": "distribution:non-publishing", "passed": distribution.get("uid") == uid and distribution.get("published") is False},
            {"name": "skill-eval:declarative-only", "passed": skill_eval.get("kind") == "declarative-only"},
            {"name": "audit:reviewed-static", "passed": build_audit.get("uid") == uid and build_audit.get("code_execution") == "none"},
            {"name": "audit:sha256-integrity", "passed": audit_integrity},
            {"name": "code:reviewed-source-integrity", "passed": code_integrity["result"] == "pass"},
            {"name": "code:spec-matches-approved-fields", "passed": spec.get("uid") == uid and spec.get("fields") == fields_expected},
            {"name": "code:functional-tests-recorded", "passed": code_report.get("uid") == uid and code_report.get("result") == "pass"
             and code_functional.get("result") == "pass" and code_functional.get("mode") == "reviewed-template-host-tests"},
        ])
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        checks.append({"name": "parse-artifacts", "passed": False, "error_type": type(exc).__name__})
    return {
        "result": "pass" if all(c["passed"] for c in checks) else "fail",
        "checks": checks,
        "note": "Mostly static checks; reviewed Python application was separately function-tested. Browser behavior, external providers, security review and market assumptions still require separate verification.",
    }
