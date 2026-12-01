"""Seven-upgrade contract tests. Initially fail before production implementation."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from frontier_forge.storage import Store
from frontier_forge.invention import create_idea, save_custom_blueprint
from frontier_forge.evaluation import append_evidence, record_trial, summarize_evidence
from frontier_forge.evolution import measure_skill
from frontier_forge.distribution import make_distribution_kit
from frontier_forge.release_pack import build_release_archive, verify_release_archive
from frontier_forge.agents import OpportunityAgent
from frontier_forge.orchestrator import run_pipeline


class ReleaseUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root = Path(self.t.name)
        self.store = Store(str(self.root / 'studio.sqlite'))
        self.addCleanup(self.store.close)

    def idea(self):
        d = create_idea('Accessible workflow tracker', 'Accessibility', 'Manual checklists take too long')
        self.store.upsert(OpportunityAgent().run(d))
        return d.uid

    def test_custom_idea_and_approval_gate(self):
        uid = self.idea()
        record = self.store.get(uid)
        self.assertEqual(record['source'], 'user-idea')
        self.assertEqual(record['source_url'], '')
        with self.assertRaises(PermissionError):
            run_pipeline(self.store, uid, str(self.root / 'out'))
        self.assertTrue(self.store.update_status(uid, 'approved'))
        save_custom_blueprint(self.store, uid, [{'key':'task','label':'Task', 'type':'text','required':True}, {'key':'minutes','label':'Minutes', 'type':'number','required':False}])
        out = run_pipeline(self.store, uid, str(self.root / 'out'))
        self.assertEqual(out['qa']['result'], 'pass')
        custom = json.loads((Path(out['directory'])/'DOMAIN_BLUEPRINT.json').read_text())
        self.assertEqual(custom['fields'][1]['key'], 'minutes')

    def test_user_input_bounds_and_html_escaping(self):
        with self.assertRaises(ValueError):
            create_idea('<img src=x onerror=1>' * 100, 'Web', 'why')
        uid=self.idea()
        self.store.update_status(uid,'approved')
        with self.assertRaises(ValueError):
            save_custom_blueprint(self.store,uid,[{'key':'x', 'label':'X','type':'script'}])
        with self.assertRaises(ValueError):
            save_custom_blueprint(self.store,uid,[{'key':'../evil', 'label':'X','type':'text'},{'key':'safe','label':'S','type':'text'}])

    def test_evidence_is_append_only_and_not_automatically_verified(self):
        uid = self.idea()
        ev=append_evidence(self.store, uid, 'https://github.com/example/one', 'Unverified competing product', 'alternative')
        ev2=append_evidence(self.store, uid, 'https://github.com/example/two', 'Another lead', 'alternative')
        self.assertNotEqual(ev['id'], ev2['id'])
        summary=summarize_evidence(self.store,uid)
        self.assertEqual(summary['count'],2)
        self.assertFalse(summary['independently_verified'])
        with self.assertRaises(ValueError):
            append_evidence(self.store,uid,'http://127.0.0.1/private','private', 'alternative')

    def test_trials_measure_only_self_reported_improvement(self):
        uid=self.idea()
        report=record_trial(self.store,uid,'draft_time',120,90,'seconds',lower_is_better=True)
        self.assertAlmostEqual(report['improvement_percent'],25)
        self.assertEqual(report['evidence_status'], 'self-reported')
        bad=record_trial(self.store,uid,'accuracy',0.8,0.7,'fraction',lower_is_better=False)
        self.assertLess(bad['improvement_percent'],0)
        with self.assertRaises(ValueError):
            record_trial(self.store,uid,'speed',0,10,'seconds',lower_is_better=True)
        with self.assertRaises(ValueError):
            record_trial(self.store,uid,'speed',float('nan'),1,'seconds',lower_is_better=True)

    def test_skill_measurement_never_installs_code(self):
        result=measure_skill(self.store,'research_signal','0.2', 10.0, 7.0, samples=3, reviewed=True)
        self.assertTrue(result['promoted'])
        self.assertFalse(result['executable_code'])
        result2=measure_skill(self.store,'research_signal','0.3', 10.0, 12.0, samples=3, reviewed=True)
        self.assertFalse(result2['promoted'])
        with self.assertRaises(PermissionError):
            measure_skill(self.store,'research_signal','0.4',10,5,samples=3,reviewed=False)

    def test_distribution_pack_does_not_publish(self):
        uid=self.idea()
        record=self.store.get(uid)
        kit=make_distribution_kit(record)
        self.assertEqual(set(kit['drafts']),{'youtube','instagram','tiktok','linkedin'})
        self.assertFalse(kit['published'])
        self.assertTrue(all('draft' in item['status'] for item in kit['drafts'].values()))
        self.assertTrue(all(len(item['caption'])<=2200 for item in kit['drafts'].values()))

    def test_release_archive_has_checksum_and_rejects_tampering(self):
        uid=self.idea(); self.store.update_status(uid,'approved')
        build=run_pipeline(self.store,uid,str(self.root/'out'))
        folder=Path(build['directory'])
        archive=build_release_archive(folder,self.root/'export.zip',uid)
        self.assertTrue(verify_release_archive(archive)['valid'])
        with zipfile.ZipFile(archive) as z:
            self.assertIn('RELEASE_MANIFEST.json',z.namelist())
            self.assertNotIn('.env',z.namelist())
        with zipfile.ZipFile(archive, 'a') as z:
            z.writestr('malicious.txt','not in manifest')
        self.assertFalse(verify_release_archive(archive)['valid'])


    def test_archive_rechecks_artifact_integrity_after_build(self):
        uid=self.idea();self.store.update_status(uid,'approved')
        build=run_pipeline(self.store,uid,str(self.root/'out'))
        folder=Path(build['directory'])
        (folder/'index.html').write_text('modified after QA',encoding='utf-8')
        with self.assertRaises(PermissionError):
            build_release_archive(folder,self.root/'tampered.zip',uid)

    def test_idea_with_markuplike_text_cannot_inject_html(self):
        d=create_idea('User <script>alert(1)</script> idea', 'Web', 'Could online notes reduce report time?')
        self.store.upsert(OpportunityAgent().run(d))
        self.store.update_status(d.uid,'approved')
        build=run_pipeline(self.store,d.uid,str(self.root/'out'))
        html=(Path(build['directory'])/'pilot_site.html').read_text(encoding='utf-8')
        self.assertNotIn('<script>alert(1)</script>',html)
        self.assertIn('&lt;script&gt;',html)

    def test_full_output_contains_seven_upgrade_artifacts(self):
        uid=self.idea(); self.store.update_status(uid,'approved')
        build=run_pipeline(self.store,uid,str(self.root/'out'))
        folder=Path(build['directory'])
        for item in ['EVIDENCE.json','EVALUATION.json','DISTRIBUTION_KIT.json','BUILD_AUDIT.json','SKILL_EVALUATION.json']:
            self.assertTrue((folder/item).is_file(),item)
        self.assertEqual(build['qa']['result'],'pass')

if __name__=='__main__': unittest.main()
