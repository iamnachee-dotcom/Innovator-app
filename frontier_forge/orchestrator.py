"""Auditable multi-agent pipeline; stage boundaries are explicit and reproducible."""
from __future__ import annotations
import json
from pathlib import Path
from .agents import ReviewAgent
from .bundle import AgentBundleFactory
from .blueprint import DomainBlueprintAgent
from .domain_app import render_domain_app
from .llm import gemini_analysis
from .outputs import build_starter
from .planning import ProductPlanner
from .product import render_workbench
from .qa import verify_artifacts
from .research import ResearchAgent
from .storage import Store
from .website import render_pilot_site
from .invention import get_custom_blueprint
from .evaluation import summarize_evidence, evaluation_report
from .distribution import make_distribution_kit
from .evolution import skill_report
from .code_factory import generate_reviewed_project, test_reviewed_project
from .skills_runtime import route_skills
from .llm import prompt_budget_preview
import hashlib


def _json_file(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_pipeline(store: Store, uid: str, output_dir: str = "output", *, live: bool = False,
                 ai: bool = False, research_agent: ResearchAgent | None = None,
                 ai_credentials: dict | None = None) -> dict:
    """Execute approved end-to-end research→plan→build→static QA, never unsafe code."""
    record = store.get(uid)
    if not record:
        raise ValueError("Opportunity does not exist")
    ReviewAgent().assert_approved(record)  # Must happen before any network or filesystem changes.
    run_id = store.start_run(uid)
    stages = []
    try:
        bundle = AgentBundleFactory().for_opportunity(record)
        stages.append("assemble-reviewed-bundle")
        research = (research_agent or ResearchAgent()).run(record, live=live)
        store.save_research(uid, research)
        stages.append("evidence-aware-research")
        plan = ProductPlanner().run(record, research)
        stages.append("falsifiable-product-plan")
        notes = (gemini_analysis(record, key=ai_credentials['GEMINI_API_KEY'],
                   model=ai_credentials['GEMINI_MODEL']) if ai and ai_credentials else
                 gemini_analysis(record) if ai else None)
        if ai:
            stages.append("optional-gemini-analysis")
        folder = build_starter(record, output_dir, ai_notes=notes)
        # Preserve the original V1 notebook, add working V2 product without removing features.
        old_index = folder / "index.html"
        if old_index.exists() and 'id="forge-seed"' not in old_index.read_text(encoding="utf-8"):
            old_index.replace(folder / "validation_notebook.html")
        (folder / "index.html").write_text(render_workbench(record, research, plan), encoding="utf-8")
        _json_file(folder / "RESEARCH.json", research)
        _json_file(folder / "PRODUCT_PLAN.json", plan)
        _json_file(folder / "AGENT_BUNDLE.json", bundle)
        _json_file(folder / "SKILL_ROUTING.json", {
            "selected": route_skills(str(record.get("title", ""))+" "+str(record.get("summary", ""))),
            "instruction_only":True, "auto_installed":False,
            "note":"Only metadata was used. Skill bodies load on demand in explicit preview or model calls."})
        _json_file(folder / "USAGE_ESTIMATE.json", prompt_budget_preview(record))
        blueprint = get_custom_blueprint(store, uid) or DomainBlueprintAgent().run(record)
        _json_file(folder / "DOMAIN_BLUEPRINT.json", blueprint)
        (folder / "domain_app.html").write_text(render_domain_app(record, blueprint), encoding="utf-8")
        stages.append("reviewed-functional-product-template")
        (folder / "pilot_site.html").write_text(render_pilot_site(record, plan), encoding="utf-8")
        stages.append("sector-specific-schema-app-generator")
        stages.append("static-pilot-website-generator")
        # Addon agents use local data only. They do not alter the prior artifacts or run user code.
        evidence = summarize_evidence(store, uid)
        evaluations = evaluation_report(store, uid)
        _json_file(folder / "EVIDENCE.json", evidence)
        _json_file(folder / "EVALUATION.json", evaluations)
        stages.append("evidence-and-baseline-ledger")
        _json_file(folder / "SKILL_EVALUATION.json", skill_report(store))
        stages.append("reviewed-declarative-skill-measurements")
        _json_file(folder / "DISTRIBUTION_KIT.json", make_distribution_kit(record))
        stages.append("creator-draft-factory-not-published")
        # V5: separately verified, byte-reviewed Python CLI app; no model code runs on the host.
        code_root = generate_reviewed_project(folder, record, blueprint)
        code_report = test_reviewed_project(code_root)
        _json_file(folder / "CODE_PROJECT_REPORT.json", {
            "uid": uid,
            "result": code_report["result"],
            "kind": "reviewed-python-cli-template",
            "test_mode": code_report["mode"],
            "source": "bundled reviewed templates, validated data-only project specification",
            "limitation": code_report["limitation"],
        })
        stages.append("reviewed-python-app-and-functional-tests")
        if code_report["result"] != "pass":
            raise RuntimeError("Generated Python app functional tests failed")
        audited={}
        for filename in ("index.html","domain_app.html","pilot_site.html","PRODUCT_PLAN.json","RESEARCH.json","DOMAIN_BLUEPRINT.json"):
            audited[filename]=hashlib.sha256((folder / filename).read_bytes()).hexdigest()
        _json_file(folder / "BUILD_AUDIT.json", {
            "uid":uid,"kind":"reviewed-template-output", "code_execution":"none",
            "approved_at_build":True,"file_sha256":audited,
            "note":"Only reviewed template code was rendered; hashes are local integrity checks, not a signature or security proof."})
        stages.append("independent-build-integrity-audit")
        qa = verify_artifacts(folder, uid)
        _json_file(folder / "QA_REPORT.json", qa)
        stages.append("static-artifact-quality-gate")
        (folder / "RUN_REPORT.md").write_text("\n".join([
            f"# Frontier Forge agent-run {run_id}", "",
            "**Mode:** " + ("Public GitHub candidate scan (read-only)" if live else "Offline; no network requests"),
            "**Optional Gemini invoked:** " + ("Yes" if ai else "No"),
            f"**Source:** {record['source_url']}",
            f"**Opportunity status at initiation:** {record['status']}",
            f"**QA static checks:** {qa['result']}",
            "", "## Stages", "", *["- " + x for x in stages], "",
            "## Evidence gaps", "", *["- " + x for x in research["limitations"]], "",
            "## Limits", "",
            "- This is a working product-validation workbench, not a novel industry-specific software invention.",
            "- Alternative search results are not validated competitors; source claims may be wrong.",
            "- Browser behavior, market demand, licenses and external API access were not independently validated by static QA.",
            "- No arbitrary, downloaded or model-generated server code was executed; only byte-verified bundled Python template tests ran locally.",
            "- No unreviewed skills were installed and no products were deployed.",
            "", "## Files", "", "- `index.html`: standalone offline-first working research product",
            "- `validation_notebook.html`: original V1 research notebook",
            "- `BRIEF.md`, `PRODUCT_PLAN.json`, `RESEARCH.json`: bounded research and specifications",
            "- `AGENT_BUNDLE.json`, `SKILL_PROPOSAL.json`: reviewable declarative module design",
            "- `pilot_site.html`: standalone pilot microsite with a downloadable brief",
            "- `QA_REPORT.json`: static verification details", "",
            "- `EVIDENCE.json`, `EVALUATION.json`: annotated sources and self-reported experiments", 
            "- `BUILD_AUDIT.json`: integrity hashes for rendered static assets", 
            "- `DISTRIBUTION_KIT.json`: creator drafts; no social media access or publishing", 
            "- `SKILL_EVALUATION.json`: data-only reviewed measurement ledger",
            "- `code_project/`: installable-free standalone Python 3.11+ CRUD CLI project, generated from reviewed source",
            "- `CODE_PROJECT_REPORT.json`: Python app functional-test result (not a security audit)", "",
        ]) + "\n", encoding="utf-8")
        (folder / "README.md").write_text(
            "# Frontier Forge V2 generated experiment and product workbench\n\n"
            "Open `index.html` for a functional offline-first research application with tasks, notes, local backup import/export and alternatives. "
            "Open `validation_notebook.html` for the preserved V1 validation checklist. "
            "Open `domain_app.html` for a functional sector-specific data capture and export app. "
            "Open `pilot_site.html` for a self-contained experimental pilot website. "
            "The `code_project` folder contains a tested local Python command-line database app using the approved field schema. "
            "Run `python forge_app.py --help` from that folder; use the dashboard's separate Code ZIP download to obtain its source. "
            "Do not interpret this as a finished industry-specific business.\n\n"
            "Review `RUN_REPORT.md` for precise capabilities and limitations. User-written research should be backed up with the Export button. "
            "No network requests or external JavaScript are made by these pages.\n", encoding="utf-8")
        if qa["result"] != "pass":
            raise RuntimeError("Artifact quality gate failed")
        if not store.update_status(uid, "built"):
            raise RuntimeError("Unable to advance approved opportunity state")
        store.finish_run(run_id, "passed", stages)
        return {"run_id": run_id, "uid": uid, "directory": str(folder), "qa": qa, "stages": stages}
    except Exception as exc:
        # Never log secrets, source text or raw provider error responses.
        store.finish_run(run_id, "failed", stages, type(exc).__name__)
        raise
