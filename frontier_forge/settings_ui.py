"""Single-screen, key-free Gemini onboarding. All status is non-sensitive."""
from __future__ import annotations
import json
from html import escape


def settings_page(csrf: str, status: dict) -> str:
    model = escape(str(status['model']), quote=True)
    state = ('Gemini is configured for this app.' if status['gemini_configured'] else
             'Gemini is not configured yet. Add your key below.')
    source = escape(str(status['source']))
    token = json.dumps(csrf)
    locked = 'disabled' if status['source'] == 'environment' else ''
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Frontier Forge · Gemini Setup</title><style>
:root{color-scheme:dark;font:16px/1.5 system-ui,Arial,sans-serif}*{box-sizing:border-box}
body{margin:0;background:#0b1424;color:#e8f6fb}main{max-width:660px;margin:auto;padding:28px 18px 65px}
.card{background:#142239;border:1px solid #3f556f;border-radius:16px;padding:22px;margin:20px 0}
a{color:#7ee9dd}h1{margin:10px 0;font-size:clamp(28px,5vw,40px)}p{color:#c1ccdb}
label{display:block;font-weight:600;margin:14px 0 6px}input[type=password],input[type=text]{width:100%;font:inherit;padding:13px;background:#0b1b2d;color:white;border:1px solid #668299;border-radius:8px}
button,.button{font:inherit;cursor:pointer;background:#176b67;border:1px solid #71a39a;border-radius:9px;padding:11px 14px;color:white;margin:8px 8px 0 0;display:inline-block;text-decoration:none}
button:disabled{opacity:.5;cursor:not-allowed}.hint{font-size:13px;color:#b6c8d9}.radio{font-weight:400}#status{min-height:2em;color:#a2f0d1}
</style></head><body><main><a href="/chat">← Back to chat</a><h1>Connect Gemini</h1>
<p>Paste your existing Gemini API key here. No terminal commands needed. This is a local-only app running on your computer.</p>
<div class="card"><h2>Connection settings</h2><p id="current" role="status">''' + escape(state) + '''</p>
<p class="hint">Configuration source: <strong id="source">''' + source + '''</strong>. A saved key is never displayed again.</p>
<form id="setup"><label for="api-key">Gemini API key</label><input id="api-key" type="password" autocomplete="off" spellcheck="false" placeholder="Paste API key" required ''' + locked + '''>
<button id="show-key" type="button" aria-pressed="false" ''' + locked + '''>Show key while entering</button>
<label for="model">Gemini model (recommended option already selected)</label><input id="model" type="text" list="model-suggestions" maxlength="80" value="''' + model + '''" required ''' + locked + '''>
<datalist id="model-suggestions"><option value="gemini-2.5-flash"><option value="gemini-2.5-flash-lite"><option value="gemini-3.8-flash"></datalist>
<button id="list-models" type="button">Find available Gemini models (1 API call)</button>
<p class="hint">Keep the suggested model, or type a model supported by your Gemini account.</p>
<label class="radio"><input type="checkbox" id="remember" checked ''' + locked + '''> Remember on this computer (owner-private file, not encrypted)</label>
<p class="hint">Session-only: uncheck Remember to hold the key in memory until the app closes. Never paste your key in chat, GitHub or a public website. Your conversation with Gemini is sent to Google only when you send it.</p>
<button id="save" type="submit" ''' + locked + '''>Save configuration</button><button id="save-chat" type="button">Save &amp; open chat</button><button id="test" type="button">Test Gemini connection (1 API call)</button>
<button id="remove" type="button" ''' + locked + '''>Remove saved key</button></form><p id="status" role="status"></p></div>
<div class="card"><h2>Private data and diagnostics</h2>
<p class="hint">Save an offline backup of your projects, conversations, evidence and agent records. It will <strong>not</strong> contain your Gemini API key or generated application folders. The download is sensitive: keep it private and out of GitHub.</p>
<button id="download-backup" type="button">Download private data backup</button>
<a class="button" href="/readiness" target="_blank" rel="noopener noreferrer">View local readiness report</a>
<p id="backup-status" role="status"></p></div>
<p><a class="button" href="/chat">Open chatbot</a><a class="button" href="/">Open invention studio</a></p>
<p class="hint">Local use only: never expose this app publicly without authentication and HTTPS. On shared devices, use session-only mode. Saved local files rely on operating-system permissions, not encryption. Gemini API quotas and billing depend on your Google project.</p>
<script>(function(){'use strict';const csrf=TOKEN;
const key=document.getElementById('api-key'),model=document.getElementById('model'),status=document.getElementById('status'),current=document.getElementById('current');
async function action(path,data){status.textContent='Working…';try{const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(data)});const json=await r.json();if(!r.ok)throw Error(json.error||'Request failed');return json;}catch(e){status.textContent=e.message||'Request failed';return null}}
function show(s){if(!s)return;current.textContent=s.gemini_configured?'Gemini is configured for this app.':'Gemini is not configured yet. Add your key below.';document.getElementById('source').textContent=s.source;model.value=s.model;key.value='';}
async function save(){if(!key.value.trim()){status.textContent='Paste a key to save, or use Open chatbot for the offline demo.';return null}return action('/settings/save',{key:key.value.trim(),model:model.value.trim(),remember:document.getElementById('remember').checked})}
document.getElementById('show-key').addEventListener('click',function(){const shown=key.type==='password';key.type=shown?'text':'password';this.setAttribute('aria-pressed',String(shown));this.textContent=shown?'Hide key':'Show key while entering'});
document.getElementById('save-chat').addEventListener('click',async()=>{if(key.value.trim()){const s=await save();if(!s)return;show(s);window.location.assign('/chat');return}
if(document.getElementById('source').textContent!=='not-configured' && document.getElementById('source').textContent!=='invalid-local-file'){window.location.assign('/chat');return}
status.textContent='Paste a Gemini key first, or use Open chatbot for the offline demo.';});
document.getElementById('setup').addEventListener('submit',async e=>{e.preventDefault();const s=await save();if(s){show(s);status.textContent='Settings saved. You may test the connection or open chat.'}});
document.getElementById('test').addEventListener('click',async()=>{const s=await action('/settings/test',{});if(s){status.textContent='Gemini returned a response. Connection works from this computer.'}});
document.getElementById('list-models').addEventListener('click',async()=>{
 const s=await action('/settings/models',{});if(!s)return;
 const list=document.getElementById('model-suggestions');list.replaceChildren();
 s.models.forEach(name=>{const option=document.createElement('option');option.value=name;list.appendChild(option)});
 status.textContent=s.models.length?'Available models loaded; select one by typing in the model field.':'The provider did not report any text-generation models for this key.';
});
document.getElementById('remove').addEventListener('click',async()=>{if(!confirm('Remove locally saved Gemini credentials?'))return;const s=await action('/settings/remove',{});if(s){show(s);status.textContent='Local credentials removed.'}});
document.getElementById('download-backup').addEventListener('click',async()=>{
 const output=document.getElementById('backup-status');
 if(!confirm('This backup contains your private local chats and projects, but not your API key. Download and keep it private?'))return;
 output.textContent='Preparing private backup...';
 try{const response=await fetch('/backup/create',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:'{}'});
 if(!response.ok)throw Error('Backup failed. Check disk space and database access.');
 const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;
 a.download='frontier-forge-PRIVATE-data-backup.zip';document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),5000);output.textContent='Private backup downloaded. Keep it offline and do not share it.';
 }catch(e){output.textContent=e.message||'Backup unavailable';}
});
})();</script></main></body></html>'''.replace('const csrf=TOKEN;', 'const csrf='+token+';')
