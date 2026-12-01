import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontier_forge.agents import OpportunityAgent
from frontier_forge.models import Discovery
from frontier_forge.sources import stable_id
from frontier_forge.storage import Store
from frontier_forge.orchestrator import run_pipeline
from frontier_forge.qa import verify_artifacts
from frontier_forge.product import render_workbench
from frontier_forge.blueprint import DomainBlueprintAgent
from frontier_forge.domain_app import render_domain_app
from frontier_forge.research import ResearchAgent
from frontier_forge.planning import ProductPlanner


def source():
    url='https://github.com/example/repo/releases/tag/2'
    return Discovery(uid=stable_id('github-release',url),title='Safe research tool',source='github-release',
                     source_url=url,published_at='2026',summary='Software testing',sector='Security')


class SecurityRegression(unittest.TestCase):
    def test_default_pipeline_makes_no_ai_or_remote_competitor_calls(self):
        with tempfile.TemporaryDirectory() as td:
            st=Store(str(Path(td)/'db.sqlite'))
            d=source();st.upsert(OpportunityAgent().run(d));st.update_status(d.uid,'approved')
            with patch('frontier_forge.orchestrator.gemini_analysis',side_effect=AssertionError('ai invoked')), \
                 patch('frontier_forge.research.fetch_json',side_effect=AssertionError('network invoked')):
                result=run_pipeline(st,d.uid,str(Path(td)/'out'))
            self.assertEqual(result['qa']['result'],'pass')
            st.close()

    def test_quality_gate_detects_missing_sector_app(self):
        with tempfile.TemporaryDirectory() as td:
            st=Store(str(Path(td)/'db.sqlite'));d=source();st.upsert(OpportunityAgent().run(d));st.update_status(d.uid,'approved')
            result=run_pipeline(st,d.uid,str(Path(td)/'out'))
            (Path(result['directory'])/'domain_app.html').unlink()
            self.assertEqual(verify_artifacts(result['directory'],d.uid)['result'],'fail')
            st.close()

    @unittest.skipUnless(shutil.which('node'), 'Node.js optional for JS syntax verification')
    def test_both_generated_javascript_bundles_parse_with_node(self):
        d=source();rec={**d.__dict__,'status':'approved','hypothesis':'Test','score':70,'risks':[],'target_user':'test'}
        research=ResearchAgent().run(rec)
        plan=ProductPlanner().run(rec,research)
        pages=[render_workbench(rec,research,plan),render_domain_app(rec,DomainBlueprintAgent().run(rec))]
        for page in pages:
            scripts=re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',page,re.DOTALL)
            js=scripts[-1]
            p=subprocess.run(['node','--check','-'],input=js,text=True,capture_output=True,timeout=5)
            self.assertEqual(p.returncode,0,p.stderr)

if __name__=='__main__':unittest.main()
