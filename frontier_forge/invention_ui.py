"""Small, owner-operated local invention lab UI. No auto-submission of prompts."""
from __future__ import annotations
from html import escape


def invention_page(csrf:str, configured:bool, sandbox:dict, prefill:dict|None=None)->str:
    prefill = prefill or {}
    name=escape(str(prefill.get("name", "")),quote=True)
    goal=escape(str(prefill.get("goal", "")))
    linked_uid=str(prefill.get("uid", ""))
    flag='Ready to request an AI build' if configured and sandbox.get('ready') else 'Setup incomplete'
    description=('Gemini key missing: open Settings.' if not configured else sandbox.get('reason',''))
    html = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Frontier Forge · Invention Lab</title><style>
:root{color-scheme:dark;font-family:system-ui,Arial}*{box-sizing:border-box}body{margin:0;background:#0b1020;color:#ebf3ff}
main{max-width:810px;margin:auto;padding:26px 16px 80px}h1{font-size:clamp(28px,5vw,45px);margin-bottom:7px}
a{color:#89e1cf}p{color:#c3d0df;line-height:1.6}label{display:block;margin:15px 0 6px;color:#c9e1e4;font-weight:600}
input:not([type=checkbox]),textarea,select{display:block;width:100%;padding:12px;border:1px solid #61758a;border-radius:10px;background:#17243a;color:#fff;font:inherit}
textarea{min-height:110px;resize:vertical}.card{border:1px solid #365167;background:#121e32;border-radius:16px;padding:19px;margin:18px 0}
button{padding:12px 17px;border:0;border-radius:10px;background:#25b09b;color:#042524;font-weight:700;cursor:pointer;font:inherit}
button:disabled{cursor:not-allowed;opacity:.55}.muted{font-size:14px;color:#a9bed3}.warning{color:#ffe2aa}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#071321;padding:14px;border-radius:10px}
</style></head><body><main><nav><a href="/chat">Chat</a> · <a href="/">Studio</a> · <a href="/settings">Gemini Settings</a></nav>
<h1>Invention Lab</h1><p>Turn an approved brief into a small Python project using Gemini. Test generated code in a local, restricted Docker container, repair at most twice, and export only when checks pass.</p>
<div class="card"><strong id="setup">'''+escape(flag)+'''</strong><p>'''+escape(description)+'''</p>
<p class="warning">This is experimental. Model-generated tests can be inadequate; a human must review and independently validate any resulting code. Never use it for sensitive production systems without a separate security review.</p></div>
<form id="lab" class="card"><label for="name">Product name</label><input id="name" required minlength="3" maxlength="80" value="%%FF_NAME%%" placeholder="Example: Local inventory tracker">
<label for="goal">What problem should it solve?</label><textarea id="goal" required minlength="12" maxlength="3000" placeholder="Describe the users, inputs, and desired outputs.">%%FF_GOAL%%</textarea>
<label for="acceptance">Acceptance checks (one per line)</label><textarea id="acceptance" required placeholder="A user can add one item&#10;A user can list saved items"></textarea>
<label for="repairs">Maximum automatic repair attempts</label><select id="repairs"><option value="0">0 — generate and test once (cheapest)</option><option selected value="1">1 — up to 2 Gemini calls</option><option value="2">2 — up to 3 Gemini calls</option></select>
<label><input id="confirm" type="checkbox" required> I approve up to the selected number of Gemini calls and container-only execution of the generated tests.</label>
<p class="muted">This app makes no model request until you press Build. A missing Docker image stops before the first request. Public deployment and posting are never automatic.</p>
<button id="go" type="submit">Build and verify project</button></form>
<div class="card" role="status"><strong>Build result</strong><p id="status">No build requested.</p><pre id="details" hidden></pre><p id="download"></p></div>
</main><script>
const token='''+__import__('json').dumps(csrf)+''';
const linkedUid=%%FF_UID%%;
const form=document.getElementById('lab');
form.addEventListener('submit',async e=>{
 e.preventDefault();const go=document.getElementById('go');go.disabled=true;
 const status=document.getElementById('status'),details=document.getElementById('details'),download=document.getElementById('download');
 status.textContent='Checking setup and generating... this can take several minutes.';details.hidden=true;download.replaceChildren();
 try{
  const checks=document.getElementById('acceptance').value.split(/\\n/).map(s=>s.trim()).filter(Boolean);
  const body={name:document.getElementById('name').value,goal:document.getElementById('goal').value,
              acceptance:checks,max_repairs:Number(document.getElementById('repairs').value),confirmed:document.getElementById('confirm').checked};
  if(linkedUid) body.uid=linkedUid;
  const res=await fetch('/invent/run',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':token},body:JSON.stringify(body)});
  const data=await res.json();status.textContent=data.status||data.error||'Request did not complete.';
  details.textContent=JSON.stringify({model_calls:data.model_calls||0,attempts:data.attempts||[],
      independent_acceptance:data.independent_acceptance||'not-verified',reason:data.reason||null},null,2);details.hidden=false;
  if(data.download_path){const link=document.createElement('a');link.href=data.download_path;link.textContent='Download tested project ZIP';download.appendChild(link)}
 }catch(err){status.textContent='Request failed. Check local app logs, connection, and Settings.'}
 finally{go.disabled=false;}
});
</script></body></html>'''

    return html.replace('%%FF_NAME%%',name).replace('%%FF_GOAL%%',goal).replace('%%FF_UID%%',__import__('json').dumps(linked_uid))
