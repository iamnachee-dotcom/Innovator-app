"""Zero-dependency CLI. Data and outputs stay local unless --ai is explicitly used."""
from __future__ import annotations
import argparse
import json
import time
from pathlib import Path
from .agents import ScoutAgent, OpportunityAgent
from .sources import github_releases, hacker_news, demo_discoveries
from .storage import Store
from .outputs import build_starter
from .llm import gemini_analysis, GeminiError
from .webapp import serve
from .skills import registered_skills
from .bundle import AgentBundleFactory
from .research import ResearchAgent
from .planning import ProductPlanner
from .orchestrator import run_pipeline
from .qa import verify_artifacts
from .feeds import arxiv_signals, youtube_signals
from .monitor import Monitor
from .bridge import import_snapshot, SnapshotError
from .health import connectivity_diagnostic, classify_scan
from .invention import create_idea, save_custom_blueprint, SECTORS
from .evaluation import append_evidence, record_trial, summarize_evidence, evaluation_report
from .evolution import measure_skill, skill_report
from .distribution import make_distribution_kit
from .release_pack import build_release_archive, verify_release_archive
from .blueprint import validate_blueprint
from .code_factory import test_reviewed_project, export_reviewed_project, verify_code_archive
from .sandbox import run_docker_tests, SandboxUnavailable
from .skills_runtime import catalog, route_skills, compose_context, focus_plan
from .efficiency import PUBLIC_CACHE
from .llm import prompt_budget_preview
from .settings import GeminiSettings, SettingsError
from .recovery import create_backup, restore_backup, verify_backup, RecoveryError
from .readiness import local_readiness
from .autonomous_invention import run_invention,verify_invention_archive,sandbox_preflight,InventionError

BASE = Path(__file__).resolve().parent


def cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Frontier Forge Studio: local-first discovery, invention and approved product builds")
    parser.add_argument("--db", default="data/forge.db", help="SQLite database filename")
    parser.add_argument("--output", default="output", help="Where to build experiment files")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Load explicitly fictional sample discovery records (offline)")
    sub.add_parser("skills", help="List built-in skills: declarative and Agent Skills instruction packs")
    routes = sub.add_parser("skill-route", help="Suggest relevant skills without loading their bodies or connecting")
    routes.add_argument("goal"); routes.add_argument("--focus", action="store_true")
    context = sub.add_parser("skill-context", help="Preview bounded skill instructions (no LLM call)")
    context.add_argument("goal"); context.add_argument("--focus", action="store_true")
    context.add_argument("--max-chars",type=int,default=1400)
    focus = sub.add_parser("focus-plan", help="Optional actionable small-step work plan; no health data")
    focus.add_argument("goal"); focus.add_argument("--focus", action="store_true")
    prompt = sub.add_parser("prompt-budget", help="Estimate Gemini request size without an API call")
    prompt.add_argument("goal")
    sub.add_parser("usage", help="Show actual in-process public-feed cache statistics")
    sub.add_parser("readiness", help="Offline local app/database/Gemini setup check; makes no API calls")
    bkp = sub.add_parser("backup-data", help="Make private SQLite data backup; excludes all API keys")
    bkp.add_argument("--dest", required=True, help="New ZIP file; never use a public repository")
    verify_bkp = sub.add_parser("verify-backup", help="Validate a local backup ZIP without restoring")
    verify_bkp.add_argument("filename")
    restore_bkp = sub.add_parser("restore-data", help="Restore private backup OFFLINE (app must be shut down)")
    restore_bkp.add_argument("filename")
    restore_bkp.add_argument("--confirm-offline", action="store_true", help="Confirm every app process using the database is closed")
    doctor = sub.add_parser("doctor", help="Diagnose local public-feed DNS and optional HTTPS")
    doctor.add_argument("--http", action="store_true", help="Check HTTPS after DNS lookup")
    snap = sub.add_parser("import-snapshot", help="Import validated connector-assisted GitHub release snapshot")
    snap.add_argument("filename", help="JSON snapshot of releases from the GitHub connector")
    scan = sub.add_parser("scan", help="Fetch GitHub releases and Hacker News stories")
    scan.add_argument("--strict", action="store_true", help="Exit with an error if any requested feed reports failures")
    scan.add_argument("--hn", type=int, default=8, help="HN stories to inspect (0-30)")
    scan.add_argument("--repos", type=int, default=7, help="GitHub repositories to inspect (0-7)")
    scan.add_argument("--arxiv", type=int, default=2, help="Public arXiv subject feeds (0-4)")
    scan.add_argument("--youtube-channel", action="append", default=[], help="Optional public YouTube channel ID (repeatable, max 10)")
    watch = sub.add_parser("watch", help="Opt-in repeated read-only monitoring while this process is running")
    watch.add_argument("--interval-minutes", type=int, default=360, help="Minutes between scans (minimum 30)")
    watch.add_argument("--runs", type=int, default=0, help="0 until interrupted; positive count for bounded testing")
    watch.add_argument("--hn", type=int, default=8)
    watch.add_argument("--repos", type=int, default=7)
    watch.add_argument("--arxiv", type=int, default=2)
    watch.add_argument("--youtube-channel", action="append", default=[])
    ls = sub.add_parser("list", help="Show locally stored opportunities")
    ls.add_argument("--limit", type=int, default=30)
    for name in ("approve", "reject"):
        sub.add_parser(name, help=f"{name.title()} a signal").add_argument("uid")
    build = sub.add_parser("build", help="Generate validation brief and interactive prototype (requires approval)")
    build.add_argument("uid")
    build.add_argument("--ai", action="store_true", help="Make exactly one explicit Gemini request")
    web = sub.add_parser("serve", help="Local development dashboard on 127.0.0.1")
    web.add_argument("--port", type=int, default=8787)
    research = sub.add_parser("research", help="Audit evidence and optionally check public GitHub alternatives")
    research.add_argument("uid")
    research.add_argument("--live", action="store_true", help="Make one read-only public GitHub query")
    plan = sub.add_parser("plan", help="Write a falsifiable product plan from local research")
    plan.add_argument("uid")
    bundle = sub.add_parser("bundle", help="Inspect allowlisted agent bundle (data only)")
    bundle.add_argument("uid")
    run = sub.add_parser("run", help="Run integrated research → plan → product → QA pipeline")
    run.add_argument("uid")
    run.add_argument("--live", action="store_true", help="Explicit one public GitHub search")
    run.add_argument("--ai", action="store_true", help="Explicit Gemini call using local env key and model")
    runs = sub.add_parser("runs", help="Show recorded, auditable pipeline runs")
    runs.add_argument("uid")
    verify = sub.add_parser("verify", help="Re-check generated product files without network")
    verify.add_argument("uid")
    new = sub.add_parser("new", help="Create a private user-originated idea without inventing a public source")
    new.add_argument("--title", required=True)
    new.add_argument("--sector", required=True, choices=sorted(SECTORS))
    new.add_argument("--problem", required=True)
    evidence = sub.add_parser("evidence", help="Append a sourced, unverified evidence annotation")
    evidence.add_argument("uid"); evidence.add_argument("--url", required=True)
    evidence.add_argument("--note", required=True)
    evidence.add_argument("--kind", default="documentation", choices=['primary','secondary','alternative','counterevidence','interview','documentation'])
    evidence.add_argument("--list", action="store_true")
    benchmark = sub.add_parser("benchmark", help="Record owner-reported baseline and candidate measurements")
    benchmark.add_argument("uid");benchmark.add_argument("--metric", required=True)
    benchmark.add_argument("--baseline", type=float, required=True); benchmark.add_argument("--candidate", type=float, required=True)
    benchmark.add_argument("--unit", required=True);benchmark.add_argument("--higher-is-better",action="store_true")
    schema = sub.add_parser("schema", help="Set reviewed custom JSON field list for an approved project")
    schema.add_argument("uid");schema.add_argument("filename")
    skill = sub.add_parser("skill-trial",help="Human-reviewed, non-executable skill measurement")
    skill.add_argument("skill_id");skill.add_argument("version")
    skill.add_argument("--baseline",type=float,required=True);skill.add_argument("--candidate",type=float,required=True)
    skill.add_argument("--samples",type=int,required=True);skill.add_argument("--reviewed",action="store_true")
    sub.add_parser("skill-report",help="Show saved skill metrics and promotion decisions")
    draft = sub.add_parser("drafts",help="Generate non-posting social content draft kit for an idea");draft.add_argument("uid")
    export = sub.add_parser("export",help="ZIP a completed reviewed project with checksums")
    export.add_argument("uid");export.add_argument("--dest",required=True)
    verifyzip = sub.add_parser("verify-zip",help="Verify SHA256 release manifest from an exported ZIP")
    verifyzip.add_argument("filename")
    codeverify = sub.add_parser("verify-code-zip", help="Verify reviewed Python code package and checksums without executing source")
    codeverify.add_argument("filename")
    codecheck = sub.add_parser("code-test", help="Rerun trusted Python CLI app tests for a completed build")
    codecheck.add_argument("uid")
    codeexport = sub.add_parser("code-export", help="Recheck and ZIP a completed Python app with a SHA256 manifest")
    codeexport.add_argument("uid");codeexport.add_argument("--dest",required=True)
    inv=sub.add_parser('invent',help='Opt-in Gemini code creation, container tests, bounded repair; no host code execution')
    inv.add_argument('brief',help='JSON file with name, goal, acceptance list')
    inv.add_argument('--confirm-api',action='store_true',help='Explicitly authorize up to 1+max-repairs Gemini calls')
    inv.add_argument('--max-repairs',type=int,choices=(0,1,2),default=1)
    inv.add_argument('--owner-acceptance',help='Optional trusted unittest .py file to run alongside generated tests')
    verify_inv=sub.add_parser('verify-invention',help='Verify a sandbox-tested code ZIP without executing code')
    verify_inv.add_argument('filename')
    sub.add_parser('invent-readiness',help='Read-only preflight check of the local code sandbox')
    sandbox = sub.add_parser("sandbox-test", help="Explicit Docker-only tests of an unreviewed project; never uses host fallback")
    sandbox.add_argument("path");sandbox.add_argument("--image", default="python:3.12-alpine")
    return parser


def main(argv=None) -> int:
    parser = cli_parser()
    args = parser.parse_args(argv)
    if args.command in ('readiness','backup-data','verify-backup','restore-data'):
        if args.command == 'readiness':
            result=local_readiness(args.db,args.output)
            print(json.dumps(result,indent=2));return 0 if result['database']['integrity_ok'] else 3
        if args.command == 'verify-backup':
            result=verify_backup(args.filename)
            print(json.dumps(result,indent=2));return 0 if result['valid'] else 3
        try:
            if args.command == 'backup-data':
                result=create_backup(args.db,args.dest)
            else:
                result=restore_backup(args.filename,args.db,confirmed=args.confirm_offline)
            print(json.dumps(result,indent=2));return 0
        except RecoveryError as exc:
            print('Recovery operation refused:',str(exc));return 4
    if args.command=='invent-readiness':
        result=sandbox_preflight()
        print(json.dumps(result,indent=2))
        return 0 if result['ready'] else 3
    if args.command=='verify-invention':
        result=verify_invention_archive(args.filename)
        print(json.dumps(result,indent=2))
        return 0 if result['valid'] else 3
    if args.command=='invent':
        try:
            if not args.confirm_api:
                print('Refused: add --confirm-api after reviewing the model-call budget.')
                return 4
            data=Path(args.brief).read_text(encoding='utf-8')
            if len(data)>8000:raise InventionError('Brief file too large')
            brief=json.loads(data)
            owner=Path(args.owner_acceptance).read_text(encoding='utf-8') if args.owner_acceptance else None
            result=run_invention(brief,Path(args.output)/'inventions',confirmed=True,
                 max_repairs=args.max_repairs,owner_acceptance=owner,
                 env=GeminiSettings(args.db).resolved_env())
            print(json.dumps(result,indent=2))
            return 0 if result['status']=='tests-passed' else 3
        except (ValueError,TypeError,OSError,PermissionError,InventionError,SettingsError):
            print('Request refused: invalid brief, missing settings, or unavailable resource.')
            return 4
    if args.command == "verify-code-zip":
        verdict = verify_code_archive(args.filename)
        print(json.dumps(verdict, indent=2))
        return 0 if verdict['valid'] else 3
    if args.command == "sandbox-test":
        try:
            result = run_docker_tests(args.path, image=args.image)
            print(json.dumps(result, indent=2))
            return 0 if result['result'] == 'pass' else 3
        except (SandboxUnavailable, OSError, ValueError) as exc:
            print(f"Container-only test unavailable: {type(exc).__name__}")
            return 3
    if args.command == "verify-zip":
        verdict = verify_release_archive(args.filename)
        print(json.dumps(verdict, indent=2))
        return 0 if verdict["valid"] else 3
    if args.command == "skills":
        for skill in registered_skills():
            print(f"[declarative] {skill['id']} - {skill['description']}")
        for entry in catalog():
            print(f"[agent-skill] {entry['name']} - {entry['description']}")
        return 0
    if args.command in ("skill-route", "skill-context", "focus-plan", "prompt-budget", "usage"):
        try:
            if args.command == "skill-route":
                output={"selected":route_skills(args.goal,focus_mode=args.focus),"network_requests":0}
            elif args.command == "skill-context":
                output=compose_context(args.goal,focus_mode=args.focus,max_chars=args.max_chars)
            elif args.command == "focus-plan":
                output=focus_plan(args.goal,focus_mode=args.focus)
            elif args.command == "prompt-budget":
                output=prompt_budget_preview({"sector":"Other", "title":args.goal, "summary":"", "source_url":""})
            else:
                output=PUBLIC_CACHE.stats()
            print(json.dumps(output,ensure_ascii=False,indent=2))
            return 0
        except ValueError as exc:
            print("Request rejected:",exc)
            return 4
    if args.command == "doctor":
        health = connectivity_diagnostic(http=args.http)
        print(json.dumps(health, indent=2))
        return 0 if health["direct_network"] in ("dns-resolves", "http-verified") else 3
    if args.command == "serve":
        serve(db=args.db, output_dir=args.output, port=args.port)
        return 0
    store = Store(args.db)
    try:
        if args.command == "new":
            try:
                discovery=create_idea(args.title,args.sector,args.problem)
                store.upsert(OpportunityAgent().run(discovery))
                print(json.dumps({"uid":discovery.uid,"status":"new","origin":"user-idea"},indent=2))
                return 0
            except ValueError as exc:
                print(f"Idea rejected: {exc}")
                return 4
        if args.command == "evidence":
            try:
                ev=append_evidence(store,args.uid,args.url,args.note,args.kind)
                print(json.dumps({"added":ev,"summary":summarize_evidence(store,args.uid)},indent=2))
                return 0
            except ValueError as exc:
                print(f"Evidence rejected: {exc}")
                return 4
        if args.command == "benchmark":
            try:
                print(json.dumps(record_trial(store,args.uid,args.metric,args.baseline,args.candidate,
                       args.unit,lower_is_better=not args.higher_is_better),indent=2))
                return 0
            except ValueError as exc:
                print(f"Benchmark rejected: {exc}")
                return 4
        if args.command == "schema":
            try:
                fields=json.loads(Path(args.filename).read_text(encoding="utf-8"))
                if Path(args.filename).stat().st_size>16000: raise ValueError('Schema too large')
                print(json.dumps(save_custom_blueprint(store,args.uid,fields),indent=2))
                return 0
            except (PermissionError,ValueError,OSError) as exc:
                print(f"Schema rejected: {type(exc).__name__}")
                return 4
        if args.command == "skill-trial":
            try:
                print(json.dumps(measure_skill(store,args.skill_id,args.version,args.baseline,args.candidate,
                      samples=args.samples,reviewed=args.reviewed),indent=2))
                return 0
            except (PermissionError,ValueError) as exc:
                print(f"Skill trial rejected: {type(exc).__name__}: {exc}")
                return 4
        if args.command == "skill-report":
            print(json.dumps(skill_report(store),indent=2));return 0
        if args.command == "drafts":
            record=store.get(args.uid)
            if not record:
                print('Missing project');return 2
            print(json.dumps(make_distribution_kit(record),indent=2));return 0
        if args.command in ("code-test", "code-export"):
            record = store.get(args.uid)
            if not record or record['status'] != 'built':
                print('Code is available only after an approved, completed pipeline run')
                return 4
            folder=Path(args.output)/f"experiment-{args.uid}"
            try:
                if verify_artifacts(folder, args.uid)['result'] != 'pass':
                    raise PermissionError('Current build failed the artifact integrity gate')
                if args.command == "code-test":
                    report=test_reviewed_project(folder/'code_project')
                    print(json.dumps(report,indent=2))
                    return 0 if report['result']=='pass' else 3
                archive=export_reviewed_project(folder/'code_project',args.dest)
                print('Verified Python code project:',archive)
                return 0
            except (ValueError,OSError,PermissionError) as exc:
                print(f"Code operation failed: {type(exc).__name__}")
                return 4
        if args.command == "export":
            record=store.get(args.uid)
            if not record or record['status'] != 'built':
                print('Only completed products can be exported');return 4
            try:
                archive=build_release_archive(Path(args.output)/f"experiment-{args.uid}",args.dest,args.uid)
                print('Reviewed archive:',archive)
                return 0
            except (ValueError,OSError,PermissionError) as exc:
                print(f"Export failed: {type(exc).__name__}")
                return 4
        if args.command == "import-snapshot":
            try:
                print(json.dumps(import_snapshot(args.filename, store), indent=2))
                return 0
            except (OSError, SnapshotError) as exc:
                print("Snapshot import rejected:", type(exc).__name__, str(exc)[:120])
                return 4
        if args.command in ("demo", "scan"):
            cache_before=PUBLIC_CACHE.stats()
            if args.command == "demo":
                records = demo_discoveries(str(BASE / "fixtures" / "discoveries.json"))
                errors = []
            else:
                if not 0 <= args.hn <= 30 or not 0 <= args.repos <= 7 or not 0 <= args.arxiv <= 4 or len(args.youtube_channel) > 10:
                    parser.error("--hn 0..30, --repos 0..7, --arxiv 0..4, up to 10 --youtube-channel values")
                github, e1 = github_releases(max_repos=args.repos) if args.repos else ([], [])
                news, e2 = hacker_news(max_stories=args.hn) if args.hn else ([], [])
                papers, e3 = arxiv_signals(max_feeds=args.arxiv) if args.arxiv else ([], [])
                videos, e4 = youtube_signals(args.youtube_channel) if args.youtube_channel else ([], [])
                records, errors = github + news + papers + videos, e1 + e2 + e3 + e4
            records = ScoutAgent().run(records)
            ranker = OpportunityAgent()
            for item in records:
                store.upsert(ranker.run(item))
            print(f"Imported {len(records)} signals ({'FICTIONAL DEMO' if args.command == 'demo' else 'live public feeds (possibly TTL-cached)'}).")
            for err in errors:
                print("SOURCE WARNING:", err)
            health = classify_scan(len(records), errors, attempted=args.command == "scan" and bool(args.repos or args.hn or args.arxiv or args.youtube_channel))
            if args.command == "scan":
                store.save_feed_report("direct", health)
                print("FEED HEALTH:", json.dumps(health))
                cache_after=PUBLIC_CACHE.stats()
                print("CONNECTION USAGE (THIS SCAN):",json.dumps({
                    "public_cache_hits":cache_after["cache_hits"]-cache_before["cache_hits"],
                    "public_network_requests":cache_after["network_requests"]-cache_before["network_requests"],
                    "warning":"A cache hit is not a fresh live source check."}))
            if not records:
                print("No signals were loaded. Check network, DNS, or rate limits; demo works offline.")
            if args.command == "scan" and args.strict and health["state"] != "ok":
                return 4
            return 0 if records else 2
        if args.command == "watch":
            if args.interval_minutes < 30 or args.runs < 0:
                parser.error("Watch needs interval >= 30 minutes and --runs >= 0")
            count = 0
            try:
                while args.runs == 0 or count < args.runs:
                    result = Monitor(store).scan_once(repos=args.repos, hn=args.hn, arxiv=args.arxiv, channels=args.youtube_channel)
                    count += 1
                    print(json.dumps(result), flush=True)
                    if args.runs and count >= args.runs:
                        break
                    time.sleep(args.interval_minutes * 60)
            except KeyboardInterrupt:
                print("Watch stopped by user; no background worker continues.")
            return 0
        if args.command == "list":
            for item in store.list(limit=args.limit):
                print(f"{item['uid']} [{item['status']:8}] [{item['sector']:13}] score {item['score']:3} "
                      f"{'[DEMO] ' if item['is_demo'] else ''}{item['title'][:82]}")
            return 0
        if args.command in ("approve", "reject"):
            if not store.update_status(args.uid, "approved" if args.command == "approve" else "rejected"):
                print("Cannot update: record missing or in disallowed state.")
                return 2
            print(f"{args.command.title()}d {args.uid}.")
            return 0
        if args.command in ("research", "plan", "bundle", "run", "runs", "verify"):
            record = store.get(args.uid)
            if not record:
                print("Unknown record ID.")
                return 2
            if args.command == "runs":
                print(json.dumps(store.runs(args.uid), indent=2))
                return 0
            if args.command == "verify":
                report = verify_artifacts(Path(args.output) / f"experiment-{args.uid}", args.uid)
                print(json.dumps(report, indent=2))
                return 0 if report["result"] == "pass" else 2
            if args.command == "bundle":
                print(json.dumps(AgentBundleFactory().for_opportunity(record), indent=2))
                return 0
            if args.command == "research":
                research = ResearchAgent().run(record, live=args.live)
                store.save_research(args.uid, research)
                print(json.dumps(research, indent=2))
                return 0
            if args.command == "plan":
                research = store.latest_research(args.uid) or ResearchAgent().run(record)
                print(json.dumps(ProductPlanner().run(record, research), indent=2))
                return 0
            if args.command == "run":
                try:
                    credentials = GeminiSettings(args.db).resolved_env() if args.ai else None
                    result = run_pipeline(store, args.uid, args.output, live=args.live, ai=args.ai,
                                          ai_credentials=credentials if credentials and credentials.get('GEMINI_API_KEY') else None)
                except (GeminiError, SettingsError, PermissionError, ValueError, OSError, RuntimeError) as exc:
                    print(f"Run not completed: {type(exc).__name__}: {exc if not isinstance(exc, GeminiError) else 'check Gemini configuration'}")
                    return 3
                print("Pipeline passed:", result["directory"])
                print("Run ID:", result["run_id"])
                print("QA checks passed:", sum(x["passed"] for x in result["qa"]["checks"]))
                return 0
        if args.command == "build":
            record = store.get(args.uid)
            if not record:
                print("Unknown record ID.")
                return 2
            if record["status"] not in ("approved", "built"):
                print("Approval required first: python -m frontier_forge approve <ID>")
                return 2
            ai_notes = None
            if args.ai:
                try:
                    credential = GeminiSettings(args.db).resolved_env()
                    ai_notes = gemini_analysis(record, key=credential.get('GEMINI_API_KEY'),
                                                model=credential.get('GEMINI_MODEL'))
                except (GeminiError, SettingsError) as exc:
                    print("Gemini not used:", type(exc).__name__, '- check Settings and model access')
                    return 3
            path = build_starter(record, args.output, ai_notes=ai_notes)
            store.update_status(args.uid, "built")
            print("Generated experiment files at", path)
            print("Includes BRIEF.md, architecture.json, source_record.json, SKILL_PROPOSAL.json, index.html, README.md")
            if ai_notes:
                print("Plus AI_NOTES.md (unverified draft)")
            return 0
    finally:
        store.close()
    return 1
