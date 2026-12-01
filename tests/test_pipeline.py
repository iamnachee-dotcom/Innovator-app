import tempfile
import unittest
from pathlib import Path
from frontier_forge.agents import ScoutAgent, OpportunityAgent
from frontier_forge.models import Discovery
from frontier_forge.storage import Store
from frontier_forge.outputs import build_starter, valid_link
from frontier_forge.sources import stable_id


def example(**kwargs):
    obj = dict(uid=stable_id("demo", "https://example.org/test"), title="<script>alert('xss')</script> test robotics tool",
               source="fictional-demo", source_url="https://example.org/test", published_at="",
               summary="A fictional open source tool", sector="Robotics", is_demo=True, metrics={})
    obj.update(kwargs)
    return Discovery(**obj)


class PipelineTests(unittest.TestCase):
    def test_dedup(self):
        self.assertEqual(1, len(ScoutAgent().run([example(), example()])))

    def test_demo_never_gets_evidence_grade(self):
        result = OpportunityAgent().run(example())
        self.assertEqual(0, result.evidence_strength)
        self.assertLessEqual(result.score, 100)
        self.assertTrue(any("DEMO" in risk for risk in result.risks))

    def test_live_record_not_claimed_verified(self):
        item = example(source="github-release", is_demo=False)
        result = OpportunityAgent().run(item)
        self.assertEqual(3, result.evidence_strength)
        self.assertTrue(any("not proof" in risk for risk in result.risks))

    def test_store_approval_preserved_on_rescan(self):
        with tempfile.TemporaryDirectory() as t:
            store = Store(str(Path(t) / "db.sqlite"))
            item = OpportunityAgent().run(example())
            store.upsert(item)
            store.update_status(item.discovery.uid, "approved")
            store.upsert(item)
            self.assertEqual("approved", store.get(item.discovery.uid)["status"])
            store.close()

    def test_approval_gate_and_safe_page(self):
        with tempfile.TemporaryDirectory() as t:
            store = Store(str(Path(t) / "db.sqlite"))
            a = OpportunityAgent().run(example())
            store.upsert(a)
            record = store.get(a.discovery.uid)
            with self.assertRaises(PermissionError):
                build_starter(record, str(Path(t) / "output"))
            self.assertFalse(store.update_status(record["uid"], "built"))
            self.assertTrue(store.update_status(record["uid"], "approved"))
            folder = build_starter(store.get(record["uid"]), str(Path(t) / "output"))
            html = (folder / "index.html").read_text()
            self.assertNotIn("<script>alert('xss')</script>", html)
            self.assertIn("&lt;script&gt;", html)
            self.assertIn("FICTIONAL INPUT", html)
            self.assertTrue((folder / "BRIEF.md").exists())
            self.assertTrue((folder / "architecture.json").exists())
            skill = __import__("json").loads((folder / "SKILL_PROPOSAL.json").read_text())
            self.assertFalse(skill["installed"])
            self.assertTrue(skill["review_required"])
            store.close()

    def test_bad_javascript_url_not_link(self):
        self.assertEqual("#", valid_link("javascript:alert(1)"))


if __name__ == "__main__":
    unittest.main()
