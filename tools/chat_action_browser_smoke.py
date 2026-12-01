"""Chromium UI acceptance for explicit research→review→approve→build (no AI calls).

When browser localhost navigation is blocked, bridge its JS fetch to Python's
verified loopback server. This does NOT assert a publicly hosted browser test.
"""
from __future__ import annotations
import os, socket, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def main():
    try:from playwright.sync_api import sync_playwright
    except ImportError:
        print('SKIP: optional playwright unavailable');return 2
    with tempfile.TemporaryDirectory() as folder:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        process=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',str(Path(folder)/'data'/'forge.db'),
            '--output',str(Path(folder)/'output'),'serve','--port',str(port)],cwd=str(ROOT),
            env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''},stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(base+'/health',timeout=.3):break
                except OSError:time.sleep(.05)
            else:raise RuntimeError('Local server not ready')
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
                page=browser.new_page(viewport={'width':1120,'height':850})
                errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
                def bridge(path,options):
                    parsed=urllib.parse.urlsplit(path);method=options.get('method','GET')
                    req=urllib.request.Request(base+parsed.path+('?'+parsed.query if parsed.query else ''),
                        method=method, data=options.get('body','').encode() if method=='POST' else None,
                        headers={k:v for k,v in options.get('headers',{}).items() if k.lower() in ('content-type','x-csrf-token')})
                    try:
                        with urllib.request.urlopen(req,timeout=20) as res:
                            return {'status':res.status,'body':res.read().decode()}
                    except urllib.error.HTTPError as exc:
                        return {'status':exc.code,'body':exc.read().decode()}
                page.expose_function('__hostRequest',bridge)
                shim="""<script>
var __store={};Object.defineProperty(window,'localStorage',{configurable:true,value:{
getItem:k=>__store[k]||null,setItem:(k,v)=>{__store[k]=v},removeItem:k=>{delete __store[k]}}});
window.fetch=async(path,opts={})=>{const d=await window.__hostRequest(path,opts);return {
ok:d.status>=200&&d.status<300,status:d.status,json:async()=>JSON.parse(d.body)}};
window.confirm=()=>true;
</script>"""
                with urllib.request.urlopen(base+'/chat',timeout=5) as res:html=res.read().decode()
                page.set_content(html.replace('<script>',shim+'<script>',1),wait_until='domcontentloaded')
                page.get_by_role('button',name='Load dated starter signals').click()
                page.wait_for_function("document.querySelector('#research-status').textContent.includes('Imported 7')",timeout=9000)
                page.locator('#research-query').fill('playwright browser')
                page.locator('#research-source').select_option('local')
                page.get_by_role('button',name='Research now').click()
                page.wait_for_function("document.querySelectorAll('.research-card').length>0",timeout=9000)
                page.get_by_role('button',name='Review for local build').first.click()
                page.wait_for_function("document.querySelector('#research-status').textContent.includes('Review ready')",timeout=9000)
                assert page.get_by_role('button',name='Approve this local experiment').count()==1
                page.get_by_role('button',name='Approve this local experiment').click()
                page.wait_for_function("document.querySelector('#research-status').textContent.includes('The build is a separate action')",timeout=9000)
                page.get_by_role('button',name='Build verified local prototype').click()
                page.wait_for_function("document.querySelector('#research-status').textContent.includes('QA pass')",timeout=15000)
                assert page.get_by_role('link',name='Product ZIP').count()==1
                assert page.get_by_role('link',name='Python source ZIP').count()==1
                screenshot=os.environ.get('FORGE_ACTION_SCREENSHOT')
                if screenshot:page.screenshot(path=screenshot,full_page=True)
                assert not errors,errors
                browser.close()
                print('CHAT ACTION BROWSER PASS: saved lead → reviewed → approved → built → download links, no JS errors; no AI calls')
        finally:
            process.terminate()
            try:process.communicate(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.communicate()

if __name__=='__main__':raise SystemExit(main() or 0)
