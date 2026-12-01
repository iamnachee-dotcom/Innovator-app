"""Behavior-first tests for a reviewed, reproducible Python product scaffold."""
import json
import tempfile
import unittest
from pathlib import Path

from frontier_forge.code_factory import generate_reviewed_project, verify_reviewed_project, test_reviewed_project, export_reviewed_project, verify_code_archive
from frontier_forge.sandbox import run_docker_tests, SandboxUnavailable
from frontier_forge.invention import create_idea
from frontier_forge.agents import OpportunityAgent
from frontier_forge.storage import Store
from frontier_forge.orchestrator import run_pipeline

class CodeWorkerTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)
        self.fields=[{'key':'task','label':'Task','type':'text','required':True},{'key':'minutes','label':'Minutes','type':'number','required':False},{'key':'due','label':'Due date','type':'date','required':False}]
        self.record={'uid':'a'*20,'title':'Workflow experiments','sector':'Web'}
        self.blueprint={'source_record_id':'a'*20,'fields':self.fields,'title':'Workflow experiments'}

    def test_generates_real_verified_project(self):
        dest=generate_reviewed_project(self.root,self.record,self.blueprint)
        self.assertTrue((dest/'forge_app.py').exists())
        self.assertTrue((dest/'tests'/'test_forge_app.py').exists())
        self.assertTrue((dest/'app_spec.json').exists())
        self.assertEqual(verify_reviewed_project(dest)['result'],'pass')
        self.assertEqual(test_reviewed_project(dest)['result'],'pass')

    def test_rejects_code_tampering_before_running_or_exporting(self):
        dest=generate_reviewed_project(self.root,self.record,self.blueprint)
        with (dest/'forge_app.py').open('a') as out:out.write('\nprint("malicious")\n')
        self.assertEqual(verify_reviewed_project(dest)['result'],'fail')
        with self.assertRaises(PermissionError): test_reviewed_project(dest)
        with self.assertRaises(PermissionError): export_reviewed_project(dest,self.root/'bad.zip')

    def test_rejects_schema_injection_and_mismatched_id(self):
        bad={**self.blueprint,'fields':[{'key':'__import__("os")','label':'unsafe','type':'text'},{'key':'fine','label':'Fine','type':'text'}]}
        with self.assertRaises(ValueError):generate_reviewed_project(self.root,self.record,bad)
        bad={**self.blueprint,'source_record_id':'b'*20}
        with self.assertRaises(ValueError):generate_reviewed_project(self.root,self.record,bad)

    def test_zip_contains_code_and_sha_manifest(self):
        dest=generate_reviewed_project(self.root,self.record,self.blueprint)
        result=export_reviewed_project(dest,self.root/'app.zip')
        self.assertTrue(result.exists())
        import zipfile
        with zipfile.ZipFile(result) as z:
            self.assertIn('forge_app.py',z.namelist())
            self.assertIn('SOURCE_MANIFEST.json',z.namelist())
            self.assertNotIn('.env',z.namelist())

    def test_docker_runner_fails_closed_when_unavailable(self):
        project=generate_reviewed_project(self.root,self.record,self.blueprint)
        with self.assertRaises(SandboxUnavailable):
            run_docker_tests(project, docker_executable='/no/such/docker')

    def test_pipeline_generates_and_integrates_verified_code(self):
        store=Store(str(self.root/'state.sqlite'));self.addCleanup(store.close)
        idea=create_idea('Workflow experiments','Web','Manual research takes too much time for my team')
        store.upsert(OpportunityAgent().run(idea))
        with self.assertRaises(PermissionError):run_pipeline(store,idea.uid,str(self.root/'out'))
        self.assertTrue(store.update_status(idea.uid,'approved'))
        result=run_pipeline(store,idea.uid,str(self.root/'out'))
        directory=Path(result['directory'])
        self.assertEqual(result['qa']['result'],'pass')
        self.assertEqual(json.loads((directory/'CODE_PROJECT_REPORT.json').read_text())['result'],'pass')
        self.assertEqual(verify_reviewed_project(directory/'code_project')['result'],'pass')

    def test_qa_fails_if_generated_python_was_modified(self):
        store=Store(str(self.root/'tamper.sqlite'));self.addCleanup(store.close)
        idea=create_idea('Reviewed workflow builder','Web','Research logs need structured records')
        store.upsert(OpportunityAgent().run(idea));store.update_status(idea.uid,'approved')
        result=run_pipeline(store,idea.uid,str(self.root/'tamper-out'))
        folder=Path(result['directory'])
        from frontier_forge.qa import verify_artifacts
        from frontier_forge.release_pack import build_release_archive
        self.assertEqual(verify_artifacts(folder,idea.uid)['result'],'pass')
        (folder/'code_project'/'forge_app.py').write_text('print("unreviewed")',encoding='utf-8')
        self.assertEqual(verify_artifacts(folder,idea.uid)['result'],'fail')
        with self.assertRaises(PermissionError):
            build_release_archive(folder,self.root/'tampered.zip',idea.uid)

    def test_code_zip_independent_verification_detects_replacement(self):
        import zipfile
        folder=generate_reviewed_project(self.root,self.record,self.blueprint)
        archive=export_reviewed_project(folder,self.root/'verified-code.zip')
        self.assertTrue(verify_code_archive(archive)['valid'])
        with zipfile.ZipFile(archive,'a') as z:
            z.writestr('evil.py','print("unreviewed")')
        self.assertFalse(verify_code_archive(archive)['valid'])

    def test_rejects_modified_readme_commands(self):
        folder=generate_reviewed_project(self.root,self.record,self.blueprint)
        with (folder/'README.md').open('a',encoding='utf-8') as out:
            out.write('\nRun an unsafe command: not part of reviewed documentation\n')
        self.assertEqual(verify_reviewed_project(folder)['result'],'fail')
        with self.assertRaises(PermissionError):
            export_reviewed_project(folder,self.root/'unreviewed-docs.zip')

    def test_generated_app_command_line_roundtrip(self):
        import subprocess,sys
        folder=generate_reviewed_project(self.root,self.record,self.blueprint)
        def invoke(*arguments):
            p=subprocess.run([sys.executable,'forge_app.py','--db',str(self.root/'user-records.sqlite'),*arguments],
                             cwd=folder,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr+p.stdout)
            return json.loads(p.stdout)
        added=invoke('add','--json',json.dumps({'task':'Check a source','minutes':25,'due':'2026-11-30'}))
        self.assertGreater(added['id'],0)
        self.assertEqual(len(invoke('list','--query','Check a source')['records']),1)
        backup=self.root/'export.json'
        self.assertEqual(invoke('export',str(backup))['exported'],1)
        self.assertTrue(invoke('update',str(added['id']),'--json',json.dumps({'minutes':30}))['updated'])
        self.assertTrue(invoke('delete',str(added['id']))['deleted'])
        self.assertEqual(invoke('import',str(backup))['imported'],1)
        self.assertEqual(len(invoke('list')['records']),1)

    def test_source_export_retests_edited_spec_and_integrity(self):
        folder=generate_reviewed_project(self.root,self.record,self.blueprint)
        test_reviewed_project(folder)
        spec=json.loads((folder/'app_spec.json').read_text(encoding='utf-8'))
        spec['fields'][0]['required']=False
        (folder/'app_spec.json').write_text(json.dumps(spec),encoding='utf-8')
        exported=export_reviewed_project(folder,self.root/'edited-spec.zip')
        self.assertTrue(exported.exists())
        with __import__('zipfile').ZipFile(exported) as archive:
            self.assertTrue(json.loads(archive.read('CODE_TEST_REPORT.json'))['result']=='pass')

    def test_cli_exposes_code_workflow_and_sandbox(self):
        from frontier_forge.cli import cli_parser
        parser=cli_parser()
        self.assertEqual(parser.parse_args(['code-export','a'*20,'--dest','app.zip']).command,'code-export')
        self.assertEqual(parser.parse_args(['code-test','a'*20]).command,'code-test')
        self.assertEqual(parser.parse_args(['sandbox-test',str(self.root)]).command,'sandbox-test')
        self.assertEqual(parser.parse_args(['verify-code-zip','build.zip']).command,'verify-code-zip')

if __name__=='__main__': unittest.main()
