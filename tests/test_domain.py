import json
import tempfile
import unittest
from pathlib import Path
from frontier_forge.blueprint import DomainBlueprintAgent, validate_blueprint
from frontier_forge.domain_app import render_domain_app
from frontier_forge.agents import OpportunityAgent
from frontier_forge.models import Discovery
from frontier_forge.sources import stable_id
from frontier_forge.storage import Store
from frontier_forge.orchestrator import run_pipeline


def d(sector="Energy", title="Solar panel inspection"):
    url="https://github.com/company/solar/releases/v1"
    return Discovery(uid=stable_id("github-release",url),title=title,sector=sector,
       source="github-release",source_url=url,published_at="2026",summary="A solar engineering toolkit",metrics={})


class BlueprintTests(unittest.TestCase):
    def test_varied_sectors_produce_distinct_working_fields(self):
        r1=DomainBlueprintAgent().run({**d("Robotics").__dict__})
        r2=DomainBlueprintAgent().run({**d("Energy").__dict__})
        self.assertNotEqual([x["key"] for x in r1["fields"]],[x["key"] for x in r2["fields"]])
        self.assertEqual(r1["status"],"unvalidated prototype")
        self.assertTrue(r2["fields"])

    def test_schema_rejects_executable_field_type_and_duplicate_key(self):
        blueprint=DomainBlueprintAgent().run({**d().__dict__})
        blueprint["fields"][0]["type"]="javascript"
        with self.assertRaises(ValueError):
            validate_blueprint(blueprint)
        bp=DomainBlueprintAgent().run({**d().__dict__})
        bp["fields"][1]["key"]=bp["fields"][0]["key"]
        with self.assertRaises(ValueError):
            validate_blueprint(bp)

    def test_app_is_static_functional_and_escapes_script_breakout(self):
        record={**d(title='</script><script>alert(1)</script>') .__dict__}
        bp=DomainBlueprintAgent().run(record)
        html=render_domain_app(record,bp)
        self.assertIn('id="add-entry"',html)
        self.assertIn('id="export-entries"',html)
        self.assertIn('id="import-entries"',html)
        self.assertIn('localStorage',html)
        self.assertNotIn('</script><script>alert',html)

    def test_generated_bundle_includes_sector_specific_functional_app(self):
        with tempfile.TemporaryDirectory() as temp:
            store=Store(str(Path(temp)/"d.db"))
            item=d()
            store.upsert(OpportunityAgent().run(item))
            store.update_status(item.uid,"approved")
            result=run_pipeline(store,item.uid,str(Path(temp)/"out"))
            root=Path(result["directory"])
            self.assertTrue((root/"domain_app.html").is_file())
            self.assertTrue((root/"DOMAIN_BLUEPRINT.json").is_file())
            self.assertEqual(json.loads((root/"QA_REPORT.json").read_text())["result"],"pass")
            store.close()

if __name__=='__main__':
    unittest.main()
