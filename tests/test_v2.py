"""Integration contracts for the cross-industry agent engine (initially red tests)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontier_forge.agents import OpportunityAgent
from frontier_forge.models import Discovery
from frontier_forge.storage import Store
from frontier_forge.sources import stable_id
from frontier_forge.research import ResearchAgent, parse_repo_candidates
from frontier_forge.planning import ProductPlanner
from frontier_forge.bundle import AgentBundleFactory
from frontier_forge.orchestrator import run_pipeline
from frontier_forge.product import render_workbench


def example(title="Open-source sensor analysis toolkit"):
    url = "https://github.com/acme/tool/releases/tag/v1"
    return Discovery(uid=stable_id("github-release", url), title=title,
                     source="github-release", source_url=url,
                     published_at="2026-11-30T12:00:00Z", summary="Tool released for research",
                     sector="Robotics", metrics={"repo": "acme/tool"})


class ResearchTests(unittest.TestCase):
    def test_offline_research_never_accesses_network_and_does_not_invent_competitors(self):
        rec = self._record()
        with patch("frontier_forge.research.fetch_json", side_effect=AssertionError("network accessed")):
            result = ResearchAgent().run(rec)
        self.assertEqual(result["candidates"], [])
        self.assertIn("not verified", " ".join(result["limitations"]).lower())
        self.assertEqual(result["source_url"], rec["source_url"])

    def test_live_research_distinguishes_candidates_and_preserves_repo_links(self):
        data = {"items": [
            {"full_name": "org/example", "html_url": "https://github.com/org/example", "description": "Another tool", "stargazers_count": 9, "license": {"spdx_id": "MIT"}},
            {"full_name": "org/evil", "html_url": "javascript:alert(1)", "description": "No", "stargazers_count": 999},
        ]}
        result = parse_repo_candidates(data)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["license_reported"], "MIT")
        self.assertEqual(result[0]["relation"], "unverified candidate")

    def test_live_research_uses_bounded_query(self):
        calls = []
        def fetch(url):
            calls.append(url)
            return {"items": []}
        result = ResearchAgent(fetcher=fetch).run(self._record(), live=True)
        self.assertLessEqual(len(calls), 1)
        self.assertTrue(calls[0].startswith("https://api.github.com/search/repositories?"))
        self.assertEqual(result["mode"], "public-api")

    @staticmethod
    def _record():
        d = example()
        return {**d.__dict__, "status": "approved", "hypothesis": "Validate sensor toolkit", "score": 61,
                "risks": ["Unverified"], "target_user": "robotics teams"}


class PlannerTests(unittest.TestCase):
    def test_product_plan_has_testable_scope_and_no_profit_promises(self):
        rec = ResearchTests._record()
        research = ResearchAgent().run(rec)
        plan = ProductPlanner().run(rec, research)
        self.assertEqual(plan["source_record_id"], rec["uid"])
        self.assertTrue(plan["acceptance_tests"])
        self.assertIn("non_goals", plan)
        self.assertIn("license", " ".join(plan["open_questions"]).lower())

    def test_bundle_factory_only_accepts_allowlisted_agents(self):
        valid = AgentBundleFactory().for_opportunity(ResearchTests._record())
        self.assertEqual(valid["review_gate"], "required")
        self.assertIn("qa", valid["agents"])
        with self.assertRaises(ValueError):
            AgentBundleFactory().validate({"agents": ["shell:curl evil"]})


class WorkbenchTests(unittest.TestCase):
    def test_html_contains_working_controls_and_no_external_assets(self):
        html = render_workbench(ResearchTests._record(), {"candidates": []}, {"acceptance_tests": ["A test"]})
        for control in ('id="add-task"', 'id="export-json"', 'id="import-json"', 'id="tasks"', 'id="notes"'):
            self.assertIn(control, html)
        self.assertNotIn('<script src="http', html)
        self.assertIn('localStorage', html)

    def test_untrusted_data_cannot_close_script_or_inject_html(self):
        rec = ResearchTests._record()
        rec["title"] = '</script><script>alert("x")</script>'
        html = render_workbench(rec, {"candidates": []}, {"acceptance_tests": []})
        self.assertNotIn('</script><script>alert', html)
        self.assertNotIn(rec["title"], html)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "db.sqlite")
        self.out = str(Path(self.tmp.name) / "out")
        self.store = Store(self.db)
        self.addCleanup(self.store.close)
        self.assessment = OpportunityAgent().run(example())
        self.store.upsert(self.assessment)
        self.uid = self.assessment.discovery.uid

    def test_unapproved_never_builds(self):
        with self.assertRaises(PermissionError):
            run_pipeline(self.store, self.uid, self.out)
        self.assertEqual(self.store.runs(self.uid), [])

    def test_approved_runs_all_agents_persists_report_and_audit(self):
        self.assertTrue(self.store.update_status(self.uid, "approved"))
        result = run_pipeline(self.store, self.uid, self.out)
        root = Path(result["directory"])
        for file in ("index.html", "BRIEF.md", "PRODUCT_PLAN.json", "RESEARCH.json", "AGENT_BUNDLE.json", "SKILL_PROPOSAL.json", "QA_REPORT.json", "RUN_REPORT.md"):
            self.assertTrue((root / file).is_file(), file)
        self.assertEqual(json.loads((root / "QA_REPORT.json").read_text())["result"], "pass")
        self.assertEqual(self.store.get(self.uid)["status"], "built")
        self.assertEqual(self.store.runs(self.uid)[0]["status"], "passed")
        self.assertEqual(self.store.latest_research(self.uid)["mode"], "offline")
        self.assertFalse(json.loads((root / "SKILL_PROPOSAL.json").read_text())["installed"])

    def test_repeat_run_does_not_overwrite_human_notes(self):
        self.store.update_status(self.uid, "approved")
        result = run_pipeline(self.store, self.uid, self.out)
        root = Path(result["directory"])
        (root / "HUMAN_NOTES.md").write_text("My private findings", encoding="utf-8")
        run_pipeline(self.store, self.uid, self.out)
        self.assertEqual((root / "HUMAN_NOTES.md").read_text(), "My private findings")
        self.assertEqual(len(self.store.runs(self.uid)), 2)


if __name__ == '__main__':
    unittest.main()

class CompatibilityTests(unittest.TestCase):
    def test_rebuilding_old_notebook_does_not_replace_v2_workbench(self):
        from frontier_forge.outputs import build_starter
        with tempfile.TemporaryDirectory() as td:
            store = Store(str(Path(td)/"test.db"))
            d = example()
            store.upsert(OpportunityAgent().run(d))
            store.update_status(d.uid, "approved")
            result = run_pipeline(store, d.uid, str(Path(td)/"out"))
            folder = Path(result["directory"])
            app_before = (folder / "index.html").read_bytes()
            readme_before = (folder / "README.md").read_bytes()
            build_starter(store.get(d.uid), str(Path(td)/"out"))
            self.assertEqual((folder / "index.html").read_bytes(), app_before)
            self.assertEqual((folder / "README.md").read_bytes(), readme_before)
            self.assertTrue((folder / "V1_NOTEBOOK_README.md").is_file())
            self.assertTrue((folder / "validation_notebook.html").is_file())
            store.close()
