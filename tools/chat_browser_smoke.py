"""Browser proof using system Chromium; optional developer dependency playwright."""
import os, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def main():
    with tempfile.TemporaryDirectory() as tmp:
        port=free_port();base=f'http://127.0.0.1:{port}'
        child=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',str(Path(tmp)/'forge.db'),'serve','--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(base+'/health',timeout=1)
                    break
                except Exception: time.sleep(.05)
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
                page=browser.new_page()
                errors=[];console_errors=[]
                page.on('pageerror',lambda exc:errors.append(str(exc)))
                page.on('console',lambda msg:console_errors.append(msg.text) if msg.type=='error' else None)
                with urllib.request.urlopen(base+'/chat',timeout=5) as rr:
                    html=rr.read().decode('utf-8')
                    assert "connect-src 'self'" in rr.headers.get('Content-Security-Policy',''), 'CSP would block chat fetch calls'
                def bridge(path, options):
                    target=urllib.parse.urlsplit(path)
                    allowed={'content-type','x-csrf-token','origin'}
                    hdr={k:v for k,v in (options.get('headers') or {}).items() if k.lower() in allowed}
                    if options.get('method')=='POST':
                        hdr.setdefault('Content-Type','application/json')
                    data=options.get('body','').encode() if options.get('method')=='POST' else None
                    outgoing=urllib.request.Request(base+target.path+('?' + target.query if target.query else ''),
                         data=data,method=options.get('method','GET'),headers=hdr)
                    try:
                        with urllib.request.urlopen(outgoing,timeout=5) as resp:
                            return {'status':resp.status,'body':resp.read().decode()}
                    except urllib.error.HTTPError as exc:
                        return {'status':exc.code,'body':exc.read().decode()}
                page.expose_function('__hostRequest',bridge)
                shim="""<script>
var __store={};Object.defineProperty(window,'localStorage',{configurable:true,value:{
  getItem:(key)=>__store[key]||null,setItem:(key,value)=>{__store[key]=value},
  removeItem:(key)=>{delete __store[key]}}});
window.fetch=async(path,options={})=>{const r=await window.__hostRequest(path,options);
  return {ok:r.status>=200&&r.status<300,status:r.status,json:async()=>JSON.parse(r.body)}};
</script>"""
                page.set_content(html.replace('<script>',shim+'<script>',1),wait_until='domcontentloaded')
                page.get_by_label('Your message').fill('Hello')
                page.get_by_role('button',name='Send message').click()
                page.wait_for_function("document.querySelectorAll('.bubble').length === 2",timeout=8000)
                assert 'Scripted offline demo' in page.locator('.bubble').last.inner_text()
                page.get_by_label('Your message').fill('Show projects')
                page.get_by_role('button',name='Send message').click()
                page.wait_for_function("document.querySelectorAll('.bubble').length === 4",timeout=8000)
                screenshot=os.environ.get('FORGE_CHAT_SCREENSHOT')
                if screenshot: page.screenshot(path=screenshot,full_page=True)
                saved=page.evaluate("localStorage.getItem('frontier_forge_chat_session')")
                assert saved and len(saved)==24
                # A second document with the same session restores from SQLite.
                shim_restore=shim.replace('var __store={};',
                    'var __store={"frontier_forge_chat_session":"'+saved+'"};')
                # A real browser reload creates a new document and cancels old async work.
                # set_content on the same page can leave the previous document's pending
                # fetch promises alive, falsely clearing the restored thread later.
                fresh=browser.new_page()
                fresh.on('pageerror',lambda exc:errors.append(str(exc)))
                fresh.on('console',lambda msg:console_errors.append(msg.text) if msg.type=='error' else None)
                fresh.expose_function('__hostRequest',bridge)
                page.close()
                page=fresh
                page.set_content(html.replace('<script>',shim_restore+'<script>',1),wait_until='domcontentloaded')
                page.wait_for_function("document.querySelectorAll('.bubble').length === 4",timeout=8000)
                page.get_by_label('Response mode').select_option('gemini')
                assert page.locator('.bubble').count()==0, 'Switching scripted-to-AI must start a separate conversation'
                page.get_by_label('Your message').fill('Hello with real AI')
                page.get_by_role('button',name='Send message').click()
                page.wait_for_function("document.querySelector('#status').textContent.toLowerCase().includes('not configured')",timeout=8000)
                assert page.locator('.bubble').count()==0, 'Unconfigured AI must not invent an answer'
                assert not errors,(errors,console_errors)
                assert not console_errors,console_errors
                print('CHAT BROWSER PASS: 2 scripted exchanges, reload, separate Gemini mode, unconfigured error, zero browser JS errors; CSP separately verified')
                browser.close()
        finally:
            child.terminate()
            try:child.wait(timeout=3)
            except subprocess.TimeoutExpired:child.kill();child.wait()
if __name__=='__main__':main()
