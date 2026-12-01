"""Loopback-only development dashboard. Not intended for public deployment."""
from __future__ import annotations
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from hmac import compare_digest
from urllib.parse import parse_qs, urlparse
from secrets import token_urlsafe
import os
import re
import json
import tempfile
from .storage import Store
from .outputs import build_starter, valid_link
from .orchestrator import run_pipeline
from .studio_ui import create_panel, record_tools
from .invention import create_idea, save_custom_blueprint
from .agents import OpportunityAgent
from .evaluation import append_evidence, record_trial, summarize_evidence, evaluation_report
from .evolution import measure_skill
from .release_pack import build_release_archive
from .code_factory import export_reviewed_project
from .qa import verify_artifacts
from .skills_runtime import catalog
from .chatbot import ChatStore, ChatError, chat_submit, gemini_ready
from .chat_ui import chat_page
from .settings import GeminiSettings, SettingsError
from .settings_ui import settings_page
from .research_tools import run_research, promote_finding, ResearchInputError
from .source_inspection import inspect_finding, InspectError
from .chat_actions import review_opportunity, approve_opportunity, build_opportunity, ActionError
from .bridge import import_snapshot, SnapshotError
from .readiness import local_readiness
from .recovery import create_backup, RecoveryError
from .runtime_guard import DatabaseGuard
from .ai_blueprints import propose_chat_blueprint, apply_chat_blueprint, BlueprintError
from .autonomous_invention import run_invention, sandbox_preflight, verify_invention_archive, InventionError
from .invention_ui import invention_page

STYLE = '''<style>
:root{color-scheme:dark;font-family:Inter,ui-sans-serif,system-ui,Arial,sans-serif}
*{box-sizing:border-box}body{margin:0;background:#0b1020;color:#eaf1fc}
main{max-width:1120px;margin:0 auto;padding:36px 22px 80px}a{color:#7dd3fc;text-decoration:none}a:hover{text-decoration:underline}
header{display:flex;justify-content:space-between;gap:20px;align-items:center;flex-wrap:wrap}
.brand{color:#70dfce;font-weight:800;letter-spacing:.12em;font-size:13px;text-transform:uppercase}
h1{font-size:clamp(30px,5vw,54px);letter-spacing:-.05em;margin:10px 0}p{line-height:1.6;color:#b5c3d6}
.muted{color:#9faec2;font-size:14px}.hero{padding:18px 0 23px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:16px 0 28px}
.stat,.card{border:1px solid #2d405d;background:#131e31;border-radius:16px;padding:18px}
.stat strong{font-size:28px;display:block;margin-bottom:4px}
.toolbar{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:24px 0}
input[type=search],input[type=text],input[type=url],input[type=number],textarea,select{padding:11px 12px;min-width:120px;max-width:100%;background:#18243a;border:1px solid #3a4b64;color:white;border-radius:9px;font:inherit}
input[type=search]{min-width:220px;flex:1}textarea{display:block;width:100%;min-height:100px;margin:10px 0;resize:vertical}
.fields{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}.fields input,.fields select{flex:1}fieldset{border:1px solid #3a4b64;border-radius:14px;margin:14px 0;padding:14px}
legend{color:#b2ddcb;font-weight:600}label{display:block;font-size:13px;margin-top:12px;color:#b5c3d6}
.studio-tools{margin-top:18px}summary{cursor:pointer;color:#80dfc9;font-weight:600}
.card{margin:12px 0}.top{display:flex;align-items:start;justify-content:space-between;gap:12px;flex-wrap:wrap}
.card h2{font-size:20px;margin:8px 0;line-height:1.35}.chip{display:inline-block;border-radius:99px;background:#293950;color:#badbdc;padding:5px 10px;font-size:12px;margin:2px 5px 2px 0}
.score{font-size:27px;color:#79e4cd;font-weight:800}.source{font-size:13px;color:#8ea4c3}
.actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:14px}
button,.button{display:inline-block;cursor:pointer;border:1px solid #4a6586;background:#203753;padding:10px 13px;color:#f5f8ff;font:inherit;font-size:13px;border-radius:8px}
button.primary{background:#147f73;border-color:#209e90}button:hover{filter:brightness(1.13)}.warning{color:#ffd193}
body.focus-view .card p:not(.focus-action){display:none}body.focus-view .studio-tools{display:none}
body.focus-view article.card{border-color:#5da995}body.focus-view .focus-action{display:block}
.focus-action{color:#d2f4e8}.banner{border:1px solid #4e6075;border-radius:12px;padding:15px;margin:15px 0;background:#172238}
code{color:#c1f2dd}.empty{padding:28px;border:1px dashed #607086;border-radius:14px}
</style>'''


def dashboard(store: Store, csrf: str, message: str = "") -> str:
    rows = store.list(limit=400)
    c = {key: sum(r["status"] == key for r in rows) for key in ("new", "approved", "built", "rejected")}
    cards = []
    for r in rows:
        title, sector, summary = escape(r["title"]), escape(r["sector"]), escape(r["summary"])
        status = escape(r["status"])
        url = escape(valid_link(r["source_url"]), quote=True)
        source_anchor = (f'<a target="_blank" rel="noopener noreferrer" href="{url}">Open source ↗</a>'
                         if r['source_url'] else 'User-authored idea · no external source')
        evidence_count=summarize_evidence(store,r['uid'])['count']
        trial_count=len(evaluation_report(store,r['uid'])['trials'])
        demo = '<span class="chip warning">FICTIONAL DEMO</span>' if r["is_demo"] else ''
        actions = []
        if r["status"] in ("new", "rejected"):
            actions.append(_button("approve", r["uid"], csrf, "Approve", primary=True))
        if r["status"] in ("new", "approved"):
            actions.append(_button("reject", r["uid"], csrf, "Reject"))
        if r["status"] in ("approved", "built"):
            actions.append(_button("build", r["uid"], csrf, "Build V1 notebook"))
            actions.append(_button("run", r["uid"], csrf, "Run full agent pipeline", primary=True))
            actions.append(_button("run-ai", r["uid"], csrf, "Run with Gemini (1 request)"))
            actions.append(f'<a class="button" href="/invent?uid={r["uid"]}">Invention Lab — generate code</a>')
        if r["status"] == "built":
            actions.append(f'<a class="button" target="_blank" rel="noopener noreferrer" href="/artifact/{r["uid"]}/index.html">Open product lab</a>')
            actions.append(f'<a class="button" target="_blank" rel="noopener noreferrer" href="/artifact/{r["uid"]}/domain_app.html">Open sector app</a>')
            actions.append(f'<a class="button" target="_blank" rel="noopener noreferrer" href="/artifact/{r["uid"]}/pilot_site.html">Open pilot website</a>')
            actions.append(f'<a class="button" href="/export/{r["uid"]}">Download verified ZIP</a>')
            actions.append(f'<a class="button" href="/code-export/{r["uid"]}">Download Python code project</a>')
        tools = record_tools(r,csrf,evidence_count,trial_count)
        next_step = ('Review the evidence and approve or reject.' if status in ('new','rejected') else
                     'Choose one measurable result, then run the agent pipeline.' if status=='approved' else
                     'Open the product and record one tested user outcome.')
        card = (f'<article class="card" data-search="{escape((r["title"]+" "+r["sector"]+" "+r["status"]).lower(),quote=True)}">'
                f'<div class="top"><div><span class="chip">{sector}</span><span class="chip">{status}</span>{demo}'
                f'<h2>{title}</h2></div><div class="score">{r["score"]}<span class="muted">/100</span></div></div>'
                f'<p class="focus-action"><strong>Next action:</strong> {escape(next_step)}</p>'
                f'<p>{summary[:400]}</p><div class="source">Evidence {r["evidence_strength"]}/5 · {escape(r["source"])} · '
                f'{source_anchor}</div>'
                f'<p class="muted"><strong>Hypothesis:</strong> {escape(r["hypothesis"])}</p>'
                f'<div class="actions">{"".join(actions)}</div>{tools}</article>')
        cards.append(card)
    content = "".join(cards) or '<div class="empty">No records yet. Run <code>python -m frontier_forge demo</code> to load fictional examples, or <code>python -m frontier_forge scan</code> to fetch public releases.</div>'
    info = f'<div class="banner" role="status">{escape(message)}</div>' if message else ''
    latest = store.latest_feed_report()
    if latest:
        health = latest['summary']
        state = health.get('state', 'unknown')
        description = ("No recent successful live feed ingestion; check local DNS or use a dated connector snapshot."
                       if state == 'failed' else
                       f"Last source ingestion: {state}, {health.get('imported', 0)} records, "
                       f"{health.get('warnings', 0)} warnings; transport {latest['mode']}.")
        info += f'<div class="banner" role="status">{escape(description)}</div>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Frontier Forge · Discovery Console</title>{STYLE}</head><body><main>
<header><div><div class="brand">✦ Frontier Forge / Local Studio</div><h1>Discover. Evaluate. Build.</h1></div><div class="muted">Local only · no automatic spending · human approval</div></header>
<div class="hero"><p><a class="button" href="/chat">Open AI chat</a> <a class="button" href="/settings">Connect Gemini / API Settings</a> <a class="button" href="/invent">Invention Lab (AI coding)</a></p><p>Explore real or demo signals, approve opportunities, and run an integrated <strong>research → plan → build → QA</strong> workflow. Scores prioritize review; they do not predict demand or profit.</p></div>
{info}<div class="banner"><button type="button" id="focus-toggle" aria-pressed="false">Enable focus-friendly view</button>
<span class="muted">Optional: show one next action per project and hide long details. No diagnosis or health data.</span>
<details><summary>Agent Skills and cost controls</summary><p>Available locally: {len(catalog())} original instruction-only skills.
Skills load selectively; public GitHub/HN responses use a short-lived cache; Gemini remains off unless explicitly requested.
To inspect routing and prompt size, run <code>python -m frontier_forge skill-route "your task" --focus</code>
and <code>python -m frontier_forge prompt-budget "your task"</code>.</p></details></div>
{create_panel(csrf)}<div class="stats"><div class="stat"><strong>{len(rows)}</strong><span class="muted">Signals</span></div>
<div class="stat"><strong>{c['new']}</strong><span class="muted">To review</span></div><div class="stat"><strong>{c['approved']}</strong><span class="muted">Approved</span></div><div class="stat"><strong>{c['built']}</strong><span class="muted">Experiments built</span></div></div>
<div class="toolbar"><input id="search" type="search" placeholder="Filter by sector, project, status…" aria-label="Filter discoveries" />
<span class="muted">To scan fresh sources: run the CLI scan command</span></div><section id="cards">{content}</section>
<p class="muted">Generated workbenches are available through Open working prototype. Research and building default to offline; this loopback server must not be exposed to the internet.</p>
</main><script>document.getElementById('focus-toggle').addEventListener('click',function(){{const active=document.body.classList.toggle('focus-view');this.setAttribute('aria-pressed',String(active));this.textContent=active?'Disable focus-friendly view':'Enable focus-friendly view';}});document.getElementById('search').addEventListener('input',function(e){{const q=e.target.value.toLowerCase();document.querySelectorAll('article[data-search]').forEach(function(a){{a.hidden=!a.dataset.search.includes(q);}});}});</script></body></html>'''


def _button(action: str, uid: str, csrf: str, title: str, primary: bool = False) -> str:
    return (f'<form method="post" action="/action/{action}"><input type="hidden" name="uid" value="{escape(uid,quote=True)}">'
            f'<input type="hidden" name="token" value="{escape(csrf,quote=True)}">'
            f'<button type="submit" class="{"primary" if primary else ""}">{escape(title)}</button></form>')


def serve(*, db: str, port: int = 8787, output_dir: str = "output") -> None:
    guard=DatabaseGuard(db).acquire()
    csrf = token_urlsafe(24)
    root_store = Store(db)
    chat_store = ChatStore(db)
    gemini_settings = GeminiSettings(db)
    class Handler(BaseHTTPRequestHandler):
        def _send(self, body: str, status: int = 200, content_type: str = "text/html; charset=utf-8"):
            raw = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(raw)

        def _valid_host(self) -> bool:
            host = self.headers.get("Host", "").split(":")[0].lower()
            return host in ("localhost", "127.0.0.1", "[::1]")

        def _settings_status(self):
            try:
                return gemini_settings.status()
            except SettingsError:
                return {'gemini_configured': False, 'source': 'invalid-local-file',
                        'model': 'gemini-2.5-flash', 'provider': 'Gemini REST',
                        'live_verified': False,
                        'storage_notice': 'Settings cannot be read. Check permissions on the local file.'}

        def do_GET(self):
            if not self._valid_host():
                return self._send("Bad host", 403, "text/plain")
            path = urlparse(self.path).path
            if path == "/invent":
                candidate=parse_qs(urlparse(self.path).query).get('uid',[''])[0]
                prefill=None
                if re.fullmatch(r'[a-f0-9]{20}',candidate):
                    record=root_store.get(candidate)
                    if record and record['status'] in ('approved','built'):
                        prefill={'name':record['title'][:80],'goal':record['summary'][:3000],'uid':candidate}
                return self._send(invention_page(csrf,self._settings_status()['gemini_configured'],sandbox_preflight(),prefill))
            if path.startswith('/invent/download/'):
                run_id=path.removeprefix('/invent/download/')
                if not re.fullmatch(r'[a-f0-9]{16}',run_id):
                    return self._send('Invalid run ID',400,'text/plain')
                target=Path(output_dir)/'inventions'/f'invention-{run_id}-sandbox-tested.zip'
                if not target.is_file() or not verify_invention_archive(target)['valid']:
                    return self._send('A verified archive is unavailable',404,'text/plain')
                raw=target.read_bytes()
                if len(raw)>200_000:return self._send('Archive too large',409,'text/plain')
                self.send_response(200)
                self.send_header('Content-Type','application/zip')
                self.send_header('Content-Disposition',f'attachment; filename="frontier-invention-{run_id}.zip"')
                self.send_header('Content-Length',str(len(raw)))
                self.send_header('Cache-Control','no-store')
                self.send_header('X-Content-Type-Options','nosniff')
                self.end_headers()
                self.wfile.write(raw)
                return
            if path == "/settings":
                return self._send(settings_page(csrf, self._settings_status()))
            if path == "/settings/status":
                return self._send(json.dumps(self._settings_status()),200,"application/json; charset=utf-8")
            if path == "/chat":
                return self._send(chat_page(csrf,self._settings_status()['gemini_configured']))
            if path == "/chat/status":
                return self._send(json.dumps(self._settings_status()),
                                  200,"application/json; charset=utf-8")
            if path == "/chat/research/history":
                sid=parse_qs(urlparse(self.path).query).get("session_id",[""])[0]
                try:
                    reports=chat_store.research_history(sid,limit=5)
                except ChatError:
                    return self._send(json.dumps({"error":"Unknown or invalid conversation."}),400,"application/json; charset=utf-8")
                return self._send(json.dumps({"session_id":sid,"reports":reports}),200,"application/json; charset=utf-8")
            if path == "/chat/history":
                sid=parse_qs(urlparse(self.path).query).get("session_id",[""])[0]
                try:
                    history=chat_store.history(sid,limit=50)
                except ChatError:
                    return self._send(json.dumps({"error":"Unknown or invalid conversation."}),400,"application/json; charset=utf-8")
                return self._send(json.dumps({"session_id":sid,"messages":history}),200,"application/json; charset=utf-8")
            if path == "/readiness":
                status=local_readiness(db,output_dir)
                # Reflect the active session-only config without making an API call.
                active=self._settings_status()
                status['gemini']={'configured':active['gemini_configured'],
                                  'model':active['model'],'live_tested':active['live_verified'],
                                  'note':'Live status refers only to explicit connection tests in this running session.'}
                return self._send(json.dumps(status),200,"application/json; charset=utf-8")
            if path == "/health":
                return self._send('{"status":"ok","version":"studio"}', 200, "application/json")
            if path.startswith("/code-export/"):
                uid=path.removeprefix('/code-export/')
                if not re.fullmatch(r'[a-f0-9]{20}', uid):
                    return self._send('Invalid ID',400,'text/plain')
                record=root_store.get(uid)
                if not record or record['status']!='built':
                    return self._send('Not available',404,'text/plain')
                try:
                    project=Path(output_dir)/f'experiment-{uid}'
                    if verify_artifacts(project,uid)['result']!='pass':
                        raise PermissionError('QA integrity gate failed')
                    with tempfile.TemporaryDirectory() as tmp:
                        archive=export_reviewed_project(project/'code_project',Path(tmp)/'code.zip')
                        raw=archive.read_bytes()
                    if len(raw)>2_000_000:raise ValueError('Code archive too large')
                except (OSError,ValueError,PermissionError):
                    return self._send('Code integrity check failed',409,'text/plain')
                self.send_response(200)
                self.send_header('Content-Type','application/zip')
                self.send_header('Content-Disposition',f'attachment; filename="frontier-forge-code-{uid}.zip"')
                self.send_header('Content-Length',str(len(raw)))
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Cache-Control','no-store')
                self.end_headers()
                self.wfile.write(raw)
                return
            if path.startswith("/export/"):
                uid=path.removeprefix('/export/')
                if not re.fullmatch(r'[a-f0-9]{20}',uid):
                    return self._send('Invalid ID',400,'text/plain')
                record=root_store.get(uid)
                if not record or record['status']!='built':
                    return self._send('Not available',404,'text/plain')
                try:
                    with tempfile.TemporaryDirectory() as folder:
                        archive=build_release_archive(Path(output_dir)/f'experiment-{uid}',Path(folder)/'reviewed.zip',uid)
                        raw=archive.read_bytes()
                    if len(raw)>5_000_000: raise ValueError('Archive too large')
                except (OSError,ValueError,PermissionError):
                    return self._send('Export integrity check failed',409,'text/plain')
                self.send_response(200)
                self.send_header('Content-Type','application/zip')
                self.send_header('Content-Disposition',f'attachment; filename="frontier-forge-{uid}.zip"')
                self.send_header('Content-Length',str(len(raw)))
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Cache-Control','no-store')
                self.end_headers()
                self.wfile.write(raw)
                return
            if path.startswith("/artifact/"):
                segments = path[len("/artifact/"):].split("/")
                if len(segments) == 1:
                    uid, filename = segments[0], "index.html"
                elif len(segments) == 2:
                    uid, filename = segments
                else:
                    return self._send("Invalid artifact path", 400, "text/plain")
                if filename not in ("index.html", "domain_app.html", "validation_notebook.html", "pilot_site.html") or not re.fullmatch(r"[a-f0-9]{20}", uid):
                    return self._send("Invalid ID or artifact name", 400, "text/plain")
                record = root_store.get(uid)
                if not record or record["status"] != "built":
                    return self._send("Not found", 404, "text/plain")
                root = Path(output_dir).resolve()
                target = (root / f"experiment-{uid}" / filename).resolve()
                if not target.is_relative_to(root) or not target.is_file() or target.stat().st_size > 1_000_000:
                    return self._send("Not found", 404, "text/plain")
                # A built preview is not automatically trustworthy after generation:
                # reject post-QA edits instead of serving modified JavaScript/HTML.
                try:
                    if verify_artifacts(target.parent, uid)['result'] != 'pass':
                        return self._send("Artifact integrity check failed", 409, "text/plain")
                except (OSError, ValueError, TypeError, KeyError):
                    return self._send("Artifact integrity check failed", 409, "text/plain")
                return self._send(target.read_text(encoding="utf-8"))
            if path != "/":
                return self._send("Not found", 404, "text/plain")
            return self._send(dashboard(root_store, csrf))

        def do_POST(self):
            if not self._valid_host():
                return self._send("Bad host", 403, "text/plain")
            origin = self.headers.get("Origin", "")
            if origin and origin not in (f"http://localhost:{port}", f"http://127.0.0.1:{port}"):
                return self._send("Bad origin", 403, "text/plain")
            action_path = urlparse(self.path).path
            if action_path == '/invent/run':
                if not compare_digest(self.headers.get('X-CSRF-Token',''),csrf):
                    return self._send(json.dumps({'error':'Invalid CSRF token.'}),403,'application/json; charset=utf-8')
                if self.headers.get('Content-Type','').split(';')[0].strip().lower() != 'application/json':
                    return self._send(json.dumps({'error':'Expected JSON.'}),415,'application/json; charset=utf-8')
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if not 1<=size<=7000:raise ValueError()
                    request=json.loads(self.rfile.read(size))
                    if not isinstance(request,dict) or not {'name','goal','acceptance','max_repairs','confirmed'}<=set(request) or not set(request)<={'name','goal','acceptance','max_repairs','confirmed','uid'}:
                        raise ValueError()
                    if request['confirmed'] is not True:raise PermissionError()
                    repairs=request.pop('max_repairs')
                    request.pop('confirmed')
                    linked=request.pop('uid',None)
                    if linked is not None:
                        if not isinstance(linked,str) or not re.fullmatch(r'[a-f0-9]{20}',linked):raise ValueError()
                        original=root_store.get(linked)
                        if not original or original['status'] not in ('approved','built'):
                            raise PermissionError('Opportunity must be approved')
                        if request['name'] != original['title'][:80] or request['goal'] != original['summary'][:3000]:
                            raise PermissionError('Reviewed source changed; return to Studio')
                    # The default sandbox preflight blocks costly AI requests when Docker is absent.
                    result=run_invention(request,Path(output_dir)/'inventions',confirmed=True,
                                         max_repairs=repairs,env=gemini_settings.resolved_env())
                    archive=result.pop('archive',None)
                    result.pop('workspace',None)
                    if archive:
                        run_id=Path(archive).stem.removeprefix('invention-').removesuffix('-sandbox-tested')
                        if not re.fullmatch(r'[a-f0-9]{16}',run_id):raise ValueError()
                        result['download_path']='/invent/download/'+run_id
                    if result['status']=='tests-passed':
                        status=200
                    elif result['status']=='needs-sandbox':status=503
                    else:status=422
                    return self._send(json.dumps(result),status,'application/json; charset=utf-8')
                except PermissionError:
                    return self._send(json.dumps({'error':'Explicit confirmation required.'}),403,'application/json; charset=utf-8')
                except (ValueError,TypeError,InventionError,SettingsError):
                    return self._send(json.dumps({'error':'Invalid invention brief or Gemini unavailable.'}),400,'application/json; charset=utf-8')
                except (OSError,RuntimeError):
                    return self._send(json.dumps({'error':'The invention run could not finish.'}),503,'application/json; charset=utf-8')
            if action_path == '/backup/create':
                if not compare_digest(self.headers.get('X-CSRF-Token',''),csrf):
                    return self._send(json.dumps({'error':'Invalid CSRF token.'}),403,'application/json; charset=utf-8')
                if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':
                    return self._send(json.dumps({'error':'Expected JSON.'}),415,'application/json; charset=utf-8')
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if not 1<=size<=10 or json.loads(self.rfile.read(size)) != {}: raise ValueError()
                    with tempfile.TemporaryDirectory() as tmp:
                        output=Path(tmp)/'private-backup.zip'
                        create_backup(db,output)
                        raw=output.read_bytes()
                    if len(raw)>50_100_000:raise RecoveryError('Backup too large to download.')
                except (RecoveryError,OSError,ValueError,TypeError):
                    return self._send(json.dumps({'error':'Private backup could not be created.'}),409,'application/json; charset=utf-8')
                self.send_response(200)
                self.send_header('Content-Type','application/zip')
                self.send_header('Content-Disposition','attachment; filename="frontier-forge-PRIVATE-data-backup.zip"')
                self.send_header('Content-Length',str(len(raw)))
                self.send_header('Cache-Control','no-store')
                self.send_header('X-Content-Type-Options','nosniff')
                self.end_headers();self.wfile.write(raw)
                return
            if action_path in ('/settings/save', '/settings/remove', '/settings/test', '/settings/models'):
                if not compare_digest(self.headers.get('X-CSRF-Token', ''), csrf):
                    return self._send(json.dumps({'error':'Invalid CSRF token.'}),403,'application/json; charset=utf-8')
                if self.headers.get('Content-Type','').split(';')[0].strip().lower() != 'application/json':
                    return self._send(json.dumps({'error':'Expected JSON.'}),415,'application/json; charset=utf-8')
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if not 1 <= size <= 1000: raise ValueError()
                    payload=json.loads(self.rfile.read(size))
                    if not isinstance(payload, dict): raise ValueError()
                    if action_path == '/settings/save':
                        if set(payload) != {'key','model','remember'}: raise ValueError()
                        result=gemini_settings.save(payload['key'],payload['model'],remember=payload['remember'])
                    elif action_path == '/settings/remove':
                        if payload: raise ValueError()
                        result=gemini_settings.remove()
                    elif action_path == '/settings/models':
                        if payload: raise ValueError()
                        result=gemini_settings.available_models()
                    else:
                        if payload: raise ValueError()
                        # Deliberate user-triggered, single request; does not persist model output.
                        from .chatbot import gemini_reply
                        env=gemini_settings.resolved_env()
                        if not gemini_ready(env):
                            raise SettingsError('Add your Gemini key before testing the connection.')
                        gemini_reply('Reply with the single word READY.', [],env=env)
                        gemini_settings.mark_live_verified()
                        result={'connection_test':'response-received', 'live_verified':True}
                except ChatError as exc:
                    return self._send(json.dumps({'error':str(exc)}),503,'application/json; charset=utf-8')
                except SettingsError as exc:
                    return self._send(json.dumps({'error':str(exc)}),400,'application/json; charset=utf-8')
                except (ValueError,UnicodeError,TypeError):
                    return self._send(json.dumps({'error':'Invalid settings payload.'}),400,'application/json; charset=utf-8')
                return self._send(json.dumps(result),200,'application/json; charset=utf-8')
            if action_path in ('/chat/action/propose-blueprint','/chat/action/apply-blueprint'):
                if not compare_digest(self.headers.get('X-CSRF-Token',''),csrf):
                    return self._send(json.dumps({'error':'Invalid CSRF token.'}),403,'application/json; charset=utf-8')
                if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':
                    return self._send(json.dumps({'error':'Expected JSON.'}),415,'application/json; charset=utf-8')
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if not 1<=size<=1200:raise ValueError()
                    payload=json.loads(self.rfile.read(size))
                    if not isinstance(payload,dict):raise ValueError()
                    if action_path == '/chat/action/propose-blueprint':
                        if set(payload)!={'session_id','review_token','confirmed'}:raise ValueError()
                        result=propose_chat_blueprint(chat_store,root_store,session_id=payload['session_id'],
                            review_token=payload['review_token'],confirmed=payload['confirmed'],
                            env=gemini_settings.resolved_env())
                    else:
                        if set(payload)!={'session_id','proposal_id','confirmed'}:raise ValueError()
                        result=apply_chat_blueprint(chat_store,root_store,session_id=payload['session_id'],
                            proposal_id=payload['proposal_id'],confirmed=payload['confirmed'])
                except BlueprintError as exc:
                    return self._send(json.dumps({'error':str(exc)}),400,'application/json; charset=utf-8')
                except (SettingsError,ValueError,TypeError,KeyError,UnicodeError):
                    return self._send(json.dumps({'error':'Invalid blueprint request or Gemini setup unavailable.'}),400,'application/json; charset=utf-8')
                return self._send(json.dumps(result,ensure_ascii=False),200,'application/json; charset=utf-8')
            if action_path in ("/chat/source/inspect", "/chat/action/review", "/chat/action/approve", "/chat/action/build"):
                if not compare_digest(self.headers.get('X-CSRF-Token',''),csrf):
                    return self._send(json.dumps({'error':'Invalid CSRF token.'}),403,'application/json; charset=utf-8')
                if self.headers.get('Content-Type','').split(';')[0].strip().lower() != 'application/json':
                    return self._send(json.dumps({'error':'Expected JSON.'}),415,'application/json; charset=utf-8')
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if not 1<=size<=2000:raise ValueError('Invalid size')
                    payload=json.loads(self.rfile.read(size))
                    if not isinstance(payload,dict):raise ValueError('Invalid JSON object')
                    if action_path in ("/chat/source/inspect", "/chat/action/review"):
                        if set(payload)!={'session_id','report_id','index'}:raise ValueError('Invalid fields')
                        if action_path == '/chat/source/inspect':
                            result=inspect_finding(chat_store,session_id=payload['session_id'],
                                report_id=payload['report_id'],index=payload['index'])
                        else:
                            result=review_opportunity(chat_store,root_store,session_id=payload['session_id'],
                                report_id=payload['report_id'],index=payload['index'])
                    else:
                        if set(payload)!={'session_id','review_token','confirmed'}:raise ValueError('Invalid fields')
                        if action_path == '/chat/action/approve':
                            result=approve_opportunity(chat_store,root_store,session_id=payload['session_id'],
                                review_token=payload['review_token'],confirmed=payload['confirmed'])
                        else:
                            result=build_opportunity(chat_store,root_store,session_id=payload['session_id'],
                                review_token=payload['review_token'],confirmed=payload['confirmed'],output_dir=output_dir)
                except (ActionError,InspectError,ChatError,ResearchInputError) as exc:
                    return self._send(json.dumps({'error':str(exc)}),400,'application/json; charset=utf-8')
                except (ValueError,UnicodeError,TypeError):
                    return self._send(json.dumps({'error':'Invalid action request.'}),400,'application/json; charset=utf-8')
                except (OSError,PermissionError,RuntimeError):
                    return self._send(json.dumps({'error':'Source inspection or local build failed; no successful result recorded.'}),503,'application/json; charset=utf-8')
                return self._send(json.dumps(result,ensure_ascii=False),200,'application/json; charset=utf-8')
            if action_path in ("/chat/research", "/chat/research/promote", "/chat/research/load-snapshot"):
                if not compare_digest(self.headers.get("X-CSRF-Token", ""), csrf):
                    return self._send(json.dumps({"error":"Invalid CSRF token."}),403,"application/json; charset=utf-8")
                if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                    return self._send(json.dumps({"error":"Expected JSON."}),415,"application/json; charset=utf-8")
                try:
                    size=int(self.headers.get("Content-Length","0"))
                    if not 1<=size<=2500: raise ValueError()
                    payload=json.loads(self.rfile.read(size))
                    if not isinstance(payload,dict): raise ValueError()
                    if action_path=="/chat/research":
                        if set(payload)!={'session_id','query','scope'}: raise ValueError()
                        result=run_research(chat_store,root_store,session_id=payload['session_id'],
                            query=payload['query'],scope=payload['scope'])
                    elif action_path=="/chat/research/promote":
                        if set(payload)!={'session_id','report_id','index'}: raise ValueError()
                        result=promote_finding(chat_store,root_store,session_id=payload['session_id'],
                            report_id=payload['report_id'],index=payload['index'])
                    else:
                        if payload: raise ValueError()
                        bundled=Path(__file__).resolve().parent/'fixtures'/'release_leads_2026_11_30.json'
                        result=import_snapshot(bundled,root_store)
                except (ValueError,UnicodeError,TypeError,ChatError,SnapshotError,ResearchInputError):
                    return self._send(json.dumps({"error":"Invalid research request or unavailable snapshot."}),400,"application/json; charset=utf-8")
                except OSError:
                    return self._send(json.dumps({"error":"Research snapshot unavailable on this installation."}),503,"application/json; charset=utf-8")
                return self._send(json.dumps(result,ensure_ascii=False),200,"application/json; charset=utf-8")
            if action_path == "/chat/delete":
                if not compare_digest(self.headers.get("X-CSRF-Token", ""), csrf):
                    return self._send(json.dumps({"error":"Invalid CSRF token."}),403,"application/json; charset=utf-8")
                if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                    return self._send(json.dumps({"error":"Expected JSON."}),415,"application/json; charset=utf-8")
                try:
                    size=int(self.headers.get("Content-Length","0"))
                    if not 1<=size<=1000: raise ValueError()
                    payload=json.loads(self.rfile.read(size))
                    if not isinstance(payload,dict): raise ValueError()
                    chat_store.delete_session(payload.get('session_id',''))
                except (ValueError,TypeError,ChatError):
                    return self._send(json.dumps({"error":"Invalid conversation."}),400,"application/json; charset=utf-8")
                return self._send(json.dumps({"deleted":True}),200,"application/json; charset=utf-8")
            if urlparse(self.path).path == "/chat/message":
                if not compare_digest(self.headers.get("X-CSRF-Token", ""), csrf):
                    return self._send(json.dumps({"error":"Invalid CSRF token."}),403,"application/json; charset=utf-8")
                if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                    return self._send(json.dumps({"error":"Expected JSON."}),415,"application/json; charset=utf-8")
                try:
                    size=int(self.headers.get("Content-Length","0"))
                    if not 1<=size<=8_000: raise ValueError('Invalid request size')
                    payload=json.loads(self.rfile.read(size))
                    if (not isinstance(payload,dict) or not isinstance(payload.get('include_context',False),bool)
                        or not isinstance(payload.get('include_research',False),bool)):
                        raise ValueError('Invalid payload')
                except (ValueError,UnicodeError,TypeError):
                    return self._send(json.dumps({"error":"Invalid chat payload."}),400,"application/json; charset=utf-8")
                try:
                    result=chat_submit(chat_store,root_store,session_id=payload.get('session_id',''),
                            message=payload.get('message',''),provider=payload.get('provider',''),
                            include_context=payload.get('include_context',False),
                            include_research=payload.get('include_research',False),
                            env=gemini_settings.resolved_env())
                except (ChatError,SettingsError) as exc:
                    status=503 if payload.get('provider')=='gemini' else 400
                    return self._send(json.dumps({"error":str(exc)}),status,"application/json; charset=utf-8")
                if result.get('provider') == 'gemini' and not result.get('demo'):
                    gemini_settings.mark_live_verified()
                return self._send(json.dumps(result),200,"application/json; charset=utf-8")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size < 1 or size > 15000:
                    raise ValueError()
                form = parse_qs(self.rfile.read(size).decode("utf-8"), strict_parsing=True)
                token = form.get("token", [""])[0]
                uid = form.get("uid", [""])[0]
                if not compare_digest(token, csrf) or not re.fullmatch(r"[a-f0-9]{20}", uid):
                    raise ValueError()
            except (ValueError, UnicodeError):
                return self._send("Invalid form", 400, "text/plain")
            action = urlparse(self.path).path
            if action == '/action/new':
                try:
                    idea=create_idea(form.get('title',[''])[0],form.get('sector',[''])[0],form.get('problem',[''])[0])
                    root_store.upsert(OpportunityAgent().run(idea))
                    return self._send(dashboard(root_store,csrf,'Idea saved locally. Approve it before building.'))
                except (ValueError,TypeError):
                    return self._send(dashboard(root_store,csrf,'Invalid title, sector or problem.'),400)
            if action == '/action/skill-trial':
                try:
                    trial=measure_skill(root_store,form.get('skill_id',[''])[0],form.get('version',[''])[0],
                        float(form.get('baseline',[''])[0]),float(form.get('candidate',[''])[0]),
                        samples=int(form.get('samples',[''])[0]),reviewed=form.get('reviewed',[''])[0]=='on')
                    return self._send(dashboard(root_store,csrf,'Skill evaluation saved (reviewed; no code executed).'))
                except (ValueError,PermissionError,TypeError):
                    return self._send(dashboard(root_store,csrf,'Skill trial needs reviewed, valid measurements.'),400)
            record = root_store.get(uid)
            if not record:
                return self._send("Missing record", 404, "text/plain")
            if action == '/action/evidence':
                try:
                    append_evidence(root_store,uid,form.get('url',[''])[0],form.get('note',[''])[0],form.get('kind',[''])[0])
                    message='Evidence source saved. Rebuild to update exported reports.'
                except (ValueError,TypeError):
                    return self._send(dashboard(root_store,csrf,'Evidence URL or note rejected.'),400)
            elif action == '/action/trial':
                try:
                    t=record_trial(root_store,uid,form.get('metric',[''])[0],float(form.get('baseline',[''])[0]),
                        float(form.get('candidate',[''])[0]),form.get('unit',[''])[0],
                        lower_is_better=form.get('direction',[''])[0]!='higher')
                    message=f"Self-reported change: {t['improvement_percent']:+.2f}% (unverified)."
                except (ValueError,TypeError):
                    return self._send(dashboard(root_store,csrf,'Invalid measurement.'),400)
            elif action == '/action/schema':
                try:
                    raw=form.get('fields',[''])[0]
                    if len(raw)>8000: raise ValueError('Too long')
                    spec=save_custom_blueprint(root_store,uid,json.loads(raw))
                    message=f"Custom schema saved ({len(spec['fields'])} fields). Rebuild to apply."
                except (ValueError,TypeError,PermissionError):
                    return self._send(dashboard(root_store,csrf,'Invalid schema. Use 2–8 typed fields on an approved record.'),400)
            elif action == "/action/approve":
                success = root_store.update_status(uid, "approved")
                message = "Approved for a bounded validation experiment." if success else "Unable to approve."
            elif action == "/action/reject":
                success = root_store.update_status(uid, "rejected")
                message = "Rejected for now." if success else "Unable to reject."
            elif action == "/action/build":
                try:
                    result = build_starter(record, output_dir)
                    root_store.update_status(uid, "built")
                    message = f"Generated V1 validation notebook at {result}; use Full pipeline for working research app."
                except (PermissionError, OSError, ValueError) as exc:
                    message = f"Build failed: {type(exc).__name__}"
            elif action in ("/action/run", "/action/run-ai"):
                try:
                    use_ai = action == "/action/run-ai"
                    env = gemini_settings.resolved_env() if use_ai else {}
                    if use_ai and not gemini_ready(env):
                        raise SettingsError('Gemini setup required')
                    result = run_pipeline(root_store, uid, output_dir, ai=use_ai,
                                          ai_credentials=env if use_ai else None)
                    message = f"Pipeline passed QA; run {result['run_id']}. Open working prototype from this card."
                except (PermissionError, OSError, ValueError, RuntimeError):
                    message = ("Gemini build failed; check Settings, model, network and limits. No fake AI result was created."
                               if action == "/action/run-ai" else
                               "Pipeline failed; check local logs and runs command. No external AI was used.")
            else:
                return self._send("Unknown action", 404, "text/plain")
            return self._send(dashboard(root_store, csrf, message))

        def log_message(self, format, *args):
            # No request body or API keys in log output.
            return
    print(f"Local dashboard: http://127.0.0.1:{port} (Ctrl-C to stop)")
    try:
        server = HTTPServer(("127.0.0.1", port), Handler)
        server.serve_forever()
    finally:
        chat_store.close()
        root_store.close()
        guard.release()
