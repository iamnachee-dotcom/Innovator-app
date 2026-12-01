"""Accessible local chatbot web page. All model output displayed using textContent."""
from __future__ import annotations
import json
from html import escape


def chat_page(csrf: str, gemini_configured: bool) -> str:
    token=json.dumps(csrf)
    ready='Gemini is configured (live response not tested here)' if gemini_configured else 'Not connected — use Connect Gemini to add your API key'
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Frontier Forge Assistant · Chat</title><style>
:root{color-scheme:dark;font:16px/1.5 system-ui,Arial,sans-serif}*{box-sizing:border-box}body{margin:0;background:#0a1422;color:#e5f5fb}
main{margin:auto;max-width:800px;min-height:100vh;padding:25px 18px;display:flex;flex-direction:column;gap:15px}
a{color:#80e7dc}.bar{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap}
h1{font-size:clamp(28px,6vw,40px);margin:0;letter-spacing:-.04em}p,.hint{color:#b4c5d5}p{margin:4px 0}
.panel{border:1px solid #38526b;border-radius:16px;background:#101f31;padding:16px}
#thread{flex:1;min-height:240px;max-height:60vh;overflow:auto;display:flex;flex-direction:column;gap:10px}
.bubble{border-radius:12px;padding:11px 13px;max-width:94%;white-space:pre-wrap;overflow-wrap:anywhere}
.user{background:#153e53;align-self:flex-end}.assistant{background:#1e3045;align-self:flex-start}
.meta{font-size:12px;color:#98b5c7}select,textarea{font:inherit;border:1px solid #55708b;color:#f4fcff;background:#15273d;border-radius:9px;padding:9px;width:100%}
textarea{min-height:82px;resize:vertical}button{cursor:pointer;border:1px solid #5b8c95;border-radius:9px;background:#176a67;color:white;font:inherit;padding:10px 14px}
button:disabled{opacity:.45;cursor:not-allowed}.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.row>*{flex:1}label{display:block;font-size:14px;color:#e1eff1}
#status{min-height:1.5em;color:#d7cfa4}.notice{font-size:13px;color:#b1c0d3}
.research-card{border-top:1px solid #38526b;padding:12px 0;overflow-wrap:anywhere}
.research-card strong{display:block}.research-card p{font-size:13px;line-height:1.4}
.research-card a{display:inline-block;margin:5px 0}.research-card button{margin:4px 0;background:#214662}
#research-results{max-height:420px;overflow:auto}.small{font-size:13px}
.action-review{border-left:3px solid #61c8b0;padding:12px;margin:8px 0;background:#132f3a;border-radius:8px}
.action-review button{margin-right:8px}.action-review a{display:inline-block;margin-right:14px}

#research-form input{font:inherit;background:#15273d;border:1px solid #55708b;color:white;border-radius:9px;padding:9px;width:100%}
</style></head><body><main>
<div class="bar"><a href="/">← Back to Studio</a><a href="/settings">⚙ Connect Gemini / Settings</a><a href="/invent">Invention Lab</a><span class="hint">Local only · no automatic actions</span></div>
<h1>Chat with Frontier Forge</h1><p>Ask about ideas, plans and research. <a href="/settings">Add your existing Gemini key here</a>—no terminal commands needed.</p>
<div class="panel"><label for="provider">Response mode</label><select id="provider">
<option value="demo">Scripted offline demo — NOT an AI model</option><option value="gemini" ''' + ('selected' if gemini_configured else '') + '''>Gemini live AI — sends messages to Google</option></select>
<p class="notice" id="connection">''' + escape(ready) + '''</p>
<label><input id="with-context" type="checkbox"> Include up to five saved project titles/statuses in Gemini prompts (shares those details with Google)</label>
<label><input id="with-research" type="checkbox"> Include latest research links/snippets when messaging Gemini (sends this context to Google)</label></div>
<section class="panel" aria-label="Research tools"><h2>Research tools</h2>
<p class="notice">Search saved signals or inspect public GitHub source metadata. Select a lead, review risks, explicitly approve, then separately build a local experiment. No automatic actions or Gemini calls.</p>
<form id="research-form"><label for="research-query">Research topic</label><input id="research-query" maxlength="180" required placeholder="e.g., accessible web agent workflows">
<label for="research-source">Research source</label><select id="research-source">
<option value="local">Source: saved local research (no connections)</option>
<option value="github">Public GitHub repository search (1 request)</option>
<option value="arxiv">Public arXiv recent RSS (1 request)</option>
<option value="all">Local + GitHub + arXiv (up to 2 requests)</option></select>
<div class="row"><button id="research-send" type="submit">Research now</button><button id="load-starter" type="button">Load dated starter signals</button></div>
</form><p class="notice">Starter signals: 7 dated GitHub release leads captured November 30, 2026; imported only when requested. Public queries go to the selected provider.</p>
<p id="research-status" role="status"></p><div id="research-results" aria-live="polite"></div></section>
<div class="panel" id="thread" role="log" aria-live="polite" aria-label="Conversation"></div>
<form id="chat-form" class="panel"><label for="message">Your message</label><textarea id="message" maxlength="2000" required placeholder="What opportunity should we investigate first?"></textarea>
<div class="row"><button id="send" type="submit">Send message</button><button type="button" id="new-chat">Start new chat (keep old locally)</button><button type="button" id="delete-chat">Delete this chat</button></div><p id="status" role="status"></p></form>
<p class="notice">Local history is stored in SQLite and is not encrypted. Gemini mode shares the chat with Google. Do not enter secrets or regulated personal records. Scripted demo responses prove interface and persistence only.</p>
<script>
(function(){'use strict';const csrf=TOKEN;
const thread=document.getElementById('thread'),status=document.getElementById('status'),
message=document.getElementById('message'),provider=document.getElementById('provider');
let session=localStorage.getItem('frontier_forge_chat_session')||'';
const preferred=provider.value;const previous=localStorage.getItem('frontier_forge_chat_provider');
if(previous && previous!==preferred){session='';localStorage.removeItem('frontier_forge_chat_session')}
localStorage.setItem('frontier_forge_chat_provider',preferred);
provider.addEventListener('change',()=>{if(session){session='';localStorage.removeItem('frontier_forge_chat_session');clear();status.textContent='New chat started for the selected response mode.'}localStorage.setItem('frontier_forge_chat_provider',provider.value)});
function bubble(role,text){const el=document.createElement('div');el.className='bubble '+(role==='user'?'user':'assistant');el.textContent=text;thread.appendChild(el);thread.scrollTop=thread.scrollHeight}
function clear(){thread.replaceChildren();status.textContent='';clearResearch()}
async function restore(){if(!session)return;try{const r=await fetch('/chat/history?session_id='+encodeURIComponent(session),{cache:'no-store'});
if(!r.ok){session='';localStorage.removeItem('frontier_forge_chat_session');return}const d=await r.json();clear();d.messages.forEach(m=>bubble(m.role,m.content))}catch(e){status.textContent='Could not restore local conversation.'}}
document.getElementById('new-chat').addEventListener('click',()=>{session='';localStorage.removeItem('frontier_forge_chat_session');clear();message.focus()});
document.getElementById('delete-chat').addEventListener('click',async()=>{if(!session){clear();return}
if(!window.confirm('Permanently delete this conversation from the local database?'))return;
try{const response=await fetch('/chat/delete',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify({session_id:session})});
if(!response.ok)throw Error('Delete failed');session='';localStorage.removeItem('frontier_forge_chat_session');clear();status.textContent='Local chat deleted.';
}catch(e){status.textContent=e.message||'Delete failed'}});
document.getElementById('chat-form').addEventListener('submit',async e=>{e.preventDefault();const text=message.value.trim();if(!text)return;
const send=document.getElementById('send');send.disabled=true;status.textContent='Waiting for reply…';
try{const response=await fetch('/chat/message',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},
body:JSON.stringify({session_id:session,message:text,provider:provider.value,include_context:document.getElementById('with-context').checked,include_research:document.getElementById('with-research').checked})});
const result=await response.json();if(!response.ok)throw Error(result.error||'Request failed');
session=result.session_id;localStorage.setItem('frontier_forge_chat_session',session);
bubble('user',text);bubble('assistant',result.answer);message.value='';status.textContent=result.demo?'Scripted demo — no AI call made.':
   (result.usage&&result.usage.provider_reported
       ? 'Gemini response received. Provider tokens this reply: '+result.usage.total_tokens+
         '; this conversation: '+result.session_usage.total_tokens+'.'
       : 'Gemini response received. Provider did not report token usage for this reply.');
}catch(err){status.textContent=err.message||'Chat request failed';}finally{send.disabled=false}});
const researchStatus=document.getElementById('research-status'),researchResults=document.getElementById('research-results');
function clearResearch(){researchResults.replaceChildren();researchStatus.textContent=''}
async function actionPost(path,payload){
 const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(payload)});
 const result=await response.json();if(!response.ok)throw Error(result.error||'Action unavailable');return result;
}
function addReviewControl(container,report,index){
  const reviewButton=document.createElement('button');reviewButton.type='button';reviewButton.textContent='Review for local build';
  const panel=document.createElement('div');panel.className='action-review';
  reviewButton.addEventListener('click',async()=>{
    reviewButton.disabled=true;panel.replaceChildren();researchStatus.textContent='Preparing human review (no AI call)…';
    try{
      const review=await actionPost('/chat/action/review',{session_id:session,report_id:report.report_id,index});
      const info=document.createElement('p');info.textContent=review.title+' — '+review.status+'. '+review.summary;panel.appendChild(info);
      const info2=document.createElement('p');info2.className='notice';
      info2.textContent=review.limitations.join(' ')+' Source inspection: '+(review.inspection?.status||'not performed');panel.appendChild(info2);
      if(review.status!=='new' && review.status!=='rejected'){
        researchStatus.textContent='Already '+review.status+'. Use Studio for existing approved projects.';return;
      }
      const approve=document.createElement('button');approve.type='button';approve.textContent='Approve this local experiment';panel.appendChild(approve);
      approve.addEventListener('click',async()=>{
        if(!window.confirm('Approve this opportunity for a LOCAL experimental build? Evidence and market demand are NOT independently validated.'))return;
        approve.disabled=true;
        try{
          const data=await actionPost('/chat/action/approve',{session_id:session,review_token:review.review_token,confirmed:true});
          researchStatus.textContent='Approved '+data.uid+'. The build is a separate action.';
          approve.remove();
          const suggest=document.createElement('button');suggest.type='button';suggest.textContent='Ask Gemini to suggest app fields (1 API call)';panel.appendChild(suggest);
          suggest.addEventListener('click',async()=>{
            if(!window.confirm('Send this approved project title and problem to Gemini for ONE data-only field suggestion? This uses your API quota. No build will run.'))return;
            suggest.disabled=true;researchStatus.textContent='Requesting one Gemini blueprint proposal...';
            try{
              const proposal=await actionPost('/chat/action/propose-blueprint',
                {session_id:session,review_token:review.review_token,confirmed:true});
              const intro=document.createElement('p');intro.textContent='Unverified field suggestion (review before applying):';panel.appendChild(intro);
              const list=document.createElement('ul');
              proposal.fields.forEach(field=>{const li=document.createElement('li');li.textContent=field.label+' — '+field.type+' ('+(field.required?'required':'optional')+')';list.appendChild(li)});
              panel.appendChild(list);
              const apply=document.createElement('button');apply.type='button';apply.textContent='Apply these fields (separate approval)';panel.appendChild(apply);
              apply.addEventListener('click',async()=>{
                if(!window.confirm('Apply these fields to the approved project? You can review them in Studio before building.'))return;
                apply.disabled=true;
                try{const result=await actionPost('/chat/action/apply-blueprint',
                   {session_id:session,proposal_id:proposal.proposal_id,confirmed:true});
                  researchStatus.textContent='Applied '+result.field_count+' reviewed fields. Click Build separately to use them.';
                  apply.textContent='Applied to approved project';
                }catch(err){researchStatus.textContent=err.message||'Could not apply fields';apply.disabled=false}
              });
              researchStatus.textContent='Gemini proposal ready for human review. No code executed.';
            }catch(err){researchStatus.textContent=err.message||'Blueprint unavailable';suggest.disabled=false}
          });
          const build=document.createElement('button');build.type='button';build.textContent='Build verified local prototype';panel.appendChild(build);
          build.addEventListener('click',async()=>{
            if(!window.confirm('Build the reviewed offline prototype now? No Gemini calls or public publishing.'))return;
            build.disabled=true;researchStatus.textContent='Running local pipeline and QA…';
            try{
              const out=await actionPost('/chat/action/build',{session_id:session,review_token:review.review_token,confirmed:true});
              researchStatus.textContent='Build '+out.status+'; QA '+out.qa.result+'. Open or download verified artifacts below.';
              const valid=/^\\/(?:artifact|export|code-export)\\/[a-f0-9]{20}(?:\\/(?:index\\.html|domain_app\\.html|pilot_site\\.html))?$/;
              for(const link of out.artifact_links){if(!valid.test(link))continue;
                const a=document.createElement('a');a.href=link;a.target='_blank';a.rel='noopener noreferrer';
                a.textContent=link.includes('code-export')?'Python source ZIP':link.includes('/export/')?'Product ZIP':link.split('/').at(-1);panel.appendChild(a)}
            }catch(err){researchStatus.textContent=err.message||'Build failed';build.disabled=false}
          });
        }catch(err){researchStatus.textContent=err.message||'Approval failed';approve.disabled=false}
      });
      researchStatus.textContent='Review ready. You must explicitly approve and then separately build.';
    }catch(err){researchStatus.textContent=err.message||'Review unavailable';reviewButton.disabled=false}
  });
  container.appendChild(reviewButton);container.appendChild(panel);
}
function addInspectControl(container,report,index){
 const inspect=document.createElement('button');inspect.type='button';inspect.textContent='Inspect GitHub source (up to 2 requests)';
 inspect.addEventListener('click',async()=>{
   inspect.disabled=true;researchStatus.textContent='Inspecting GitHub source…';
   try{const data=await actionPost('/chat/source/inspect',{session_id:session,report_id:report.report_id,index});
     const p=document.createElement('p');p.className='notice';p.textContent='Inspection: '+data.status+' · license reported: '+data.license_reported+' · '+data.warnings.join(' ')+' '+data.limitations.join(' ');container.appendChild(p);
     if(data.readme_excerpt){const excerpt=document.createElement('p');excerpt.textContent='README excerpt: '+data.readme_excerpt;container.appendChild(excerpt)}
     researchStatus.textContent='Public source inspection saved. It is not independent proof of claims.';
   }catch(err){researchStatus.textContent=err.message||'Source unavailable';inspect.disabled=false}
 });container.appendChild(inspect);
}
function showResearch(report){
  clearResearch();
  researchStatus.textContent='Result: '+report.status+' · '+report.findings.length+' lead(s) · '+report.network_sources_requested.length+' public source(s) requested. '+(report.errors||[]).join(' ');
  if(!report.findings.length){const p=document.createElement('p');p.textContent='No matching leads found. An empty result does not prove the idea is new.';researchResults.appendChild(p)}
  report.findings.forEach((item,index)=>{
    const card=document.createElement('div');card.className='research-card';
    const title=document.createElement('strong');title.textContent=item.title+' ['+item.origin+']';card.appendChild(title);
    const desc=document.createElement('p');desc.textContent=item.summary||'No description available';card.appendChild(desc);
    const provenance=document.createElement('p');provenance.className='notice';provenance.textContent=item.provenance;card.appendChild(provenance);
    if(item.url){try{const u=new URL(item.url);
      if(u.protocol==='https:'){
        const link=document.createElement('a');link.href=u.href;link.target='_blank';link.rel='noopener noreferrer';link.textContent='Open source';card.appendChild(link)
      }
    }catch(e){}}
    if(item.promotable){const save=document.createElement('button');save.type='button';save.textContent='Save as unapproved opportunity';
      save.addEventListener('click',async()=>{
        save.disabled=true;
        try{const response=await fetch('/chat/research/promote',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},
          body:JSON.stringify({session_id:session,report_id:report.report_id,index})});
          const data=await response.json();if(!response.ok)throw Error(data.error||'Could not save this lead');
          researchStatus.textContent='Saved “'+data.title+'” as '+data.status+'. Review and approve in Studio before building.';
          save.textContent='Saved to Studio: '+data.status;
          addReviewControl(card,report,index);
        }catch(err){researchStatus.textContent=err.message||'Save failed';save.disabled=false}
      });card.appendChild(save)}
    if(item.origin==='github' && item.promotable)addInspectControl(card,report,index);
    if(item.origin==='saved' && !item.is_demo)addReviewControl(card,report,index);
    researchResults.appendChild(card)
  });
}
async function restoreResearch(){if(!session)return;try{
  const response=await fetch('/chat/research/history?session_id='+encodeURIComponent(session),{cache:'no-store'});
  if(response.ok){const d=await response.json();if(d.reports.length)showResearch(d.reports[0])}
}catch(e){researchStatus.textContent='Could not restore saved research history.'}}
document.getElementById('research-form').addEventListener('submit',async e=>{
  e.preventDefault();const query=document.getElementById('research-query').value.trim();if(!query)return;
  const source=document.getElementById('research-source').value;
  const btn=document.getElementById('research-send');btn.disabled=true;researchStatus.textContent='Researching '+source+'…';
  try{const response=await fetch('/chat/research',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},
    body:JSON.stringify({session_id:session,query,scope:source})});
    const data=await response.json();if(!response.ok)throw Error(data.error||'Research unavailable');
    session=data.session_id;localStorage.setItem('frontier_forge_chat_session',session);showResearch(data)
  }catch(err){researchStatus.textContent=err.message||'Research unavailable'}finally{btn.disabled=false}
});
document.getElementById('load-starter').addEventListener('click',async()=>{
  const btn=document.getElementById('load-starter');btn.disabled=true;researchStatus.textContent='Importing dated offline signals…';
  try{const response=await fetch('/chat/research/load-snapshot',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:'{}'});
    const data=await response.json();if(!response.ok)throw Error(data.error||'Import failed');
    researchStatus.textContent='Imported '+data.fetched+' dated signals ('+data.new+' new). Search saved local research above.';
  }catch(err){researchStatus.textContent=err.message||'Import failed'}finally{btn.disabled=false}
});
restore();restoreResearch();})();
</script></main></body></html>'''.replace('const csrf=TOKEN;', 'const csrf='+token+';')
