"""Optional Chromium smoke: real local server, live browser JS, no public network."""
from __future__ import annotations
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('SKIP: Playwright is optional and not installed')
        return 2
    with tempfile.TemporaryDirectory() as folder:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        process=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',str(Path(folder)/'forge.db'),
                                  'serve','--port',str(port)],cwd=str(ROOT),
                                  env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''},
                                  stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(base+'/health',timeout=.3):break
                except OSError: time.sleep(.05)
            else:raise RuntimeError('Local server not ready')
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',
                                          args=['--no-sandbox','--disable-dev-shm-usage'])
                page=browser.new_page(viewport={'width':1150,'height':950})
                errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
                def bridge(path,options):
                    parsed=urllib.parse.urlsplit(path)
                    method=options.get('method','GET')
                    body=options.get('body')
                    headers={k:v for k,v in (options.get('headers') or {}).items()
                             if k.lower() in ('content-type','origin','x-csrf-token')}
                    request=urllib.request.Request(base+parsed.path+('?' + parsed.query if parsed.query else ''),
                        method=method, data=body.encode('utf8') if method=='POST' else None,headers=headers)
                    try:
                        with urllib.request.urlopen(request,timeout=6) as r:
                            return {'status':r.status,'body':r.read().decode()}
                    except urllib.error.HTTPError as e:
                        return {'status':e.code,'body':e.read().decode()}
                page.expose_function('__hostRequest',bridge)
                shim="""<script>
var __store={};Object.defineProperty(window,'localStorage',{configurable:true,value:{
getItem:k=>__store[k]||null,setItem:(k,v)=>{__store[k]=v},removeItem:k=>{delete __store[k]}}});
window.fetch=async(path,opts={})=>{const d=await window.__hostRequest(path,opts);
return {ok:d.status>=200&&d.status<300,status:d.status,json:async()=>JSON.parse(d.body)}};
window.confirm=()=>true;
</script>"""
                with urllib.request.urlopen(base+'/chat',timeout=4) as r:html=r.read().decode()
                page.set_content(html.replace('<script>',shim+'<script>',1),wait_until='domcontentloaded')
                assert page.locator('#research-form').count()==1
                page.get_by_role('button',name='Load dated starter signals').click()
                page.wait_for_function("document.querySelector('#research-status').textContent.includes('Imported 7')",timeout=9000)
                page.locator('#research-query').fill('playwright browser')
                page.locator('#research-source').select_option('local')
                page.get_by_role('button',name='Research now').click()
                page.wait_for_function("document.querySelectorAll('.research-card').length>0",timeout=9000)
                assert 'playwright' in page.locator('#research-results').inner_text().lower()
                assert page.get_by_role('button',name='Review for local build').count()>=1
                assert page.get_by_role('button',name='Build verified local prototype').count()==0, 'Research must not build automatically'
                assert '0 public source' in page.locator('#research-status').inner_text()
                page.get_by_label('Your message').fill('Hello')
                page.get_by_role('button',name='Send message').click()
                page.wait_for_function("document.querySelectorAll('.bubble').length===2",timeout=9000)
                assert 'Scripted offline demo' in page.locator('.bubble').last.inner_text()
                screenshot=os.environ.get('FORGE_RESEARCH_SCREENSHOT','')
                if screenshot:page.screenshot(path=screenshot,full_page=True)
                assert not errors,errors
                browser.close()
                print('RESEARCH BROWSER PASS: import dated signals → local research → scripted chat, zero live API calls, no JS errors')
        finally:
            process.terminate()
            try:process.communicate(timeout=4)
            except subprocess.TimeoutExpired:process.kill();process.communicate()

if __name__=='__main__':raise SystemExit(main() or 0)
