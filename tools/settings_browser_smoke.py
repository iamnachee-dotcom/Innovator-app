"""Optional Chromium user-flow smoke check; sends no external Gemini requests.

Uses loopback HTTP + a browser request bridge when browser-network policy blocks
localhost navigation. Does not print or screenshot any credential values.
"""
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
        print('SKIP: install the optional Playwright developer package to run browser smoke checks')
        return 2
    with tempfile.TemporaryDirectory() as folder:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''}
        process=subprocess.Popen([sys.executable,'-m','frontier_forge',
            '--db',str(Path(folder)/'forge.db'),'serve','--port',str(port)],
            cwd=str(ROOT),env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(base+'/health',timeout=.4): break
                except OSError: time.sleep(.05)
            else: raise RuntimeError('Local server could not start')
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',
                                         args=['--no-sandbox','--disable-dev-shm-usage'])
                page=browser.new_page()
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                def bridge(path, options):
                    parsed=urllib.parse.urlsplit(path)
                    headers={k:v for k,v in (options.get('headers') or {}).items()
                             if k.lower() in ('content-type','origin','x-csrf-token')}
                    method=options.get('method','GET')
                    body=options.get('body')
                    req=urllib.request.Request(base+parsed.path+('?' + parsed.query if parsed.query else ''),
                         method=method,data=body.encode('utf-8') if method=='POST' else None,
                         headers=headers)
                    try:
                        with urllib.request.urlopen(req,timeout=6) as r:
                            return {'status':r.status,'body':r.read().decode('utf-8')}
                    except urllib.error.HTTPError as e:
                        return {'status':e.code,'body':e.read().decode('utf-8')}
                page.expose_function('__hostRequest',bridge)
                shim="""<script>
var __store={};Object.defineProperty(window,'localStorage',{configurable:true,value:{
  getItem:(key)=>__store[key]||null,setItem:(key,value)=>{__store[key]=value},
  removeItem:(key)=>{delete __store[key]}}});
window.fetch=async(path,options={})=>{const r=await window.__hostRequest(path,options);
  return {ok:r.status>=200&&r.status<300,status:r.status,json:async()=>JSON.parse(r.body)}};
window.confirm=()=>true;
</script>"""
                def show(path):
                    with urllib.request.urlopen(base+path,timeout=5) as response:
                        html=response.read().decode('utf-8')
                    page.set_content(html.replace('<script>',shim+'<script>',1),wait_until='domcontentloaded')
                page.set_viewport_size({'width':390,'height':780})
                show('/settings')
                assert page.get_by_role('heading',name='Connect Gemini').count()==1
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 2'), 'Mobile horizontal overflow'
                assert page.get_by_role('button',name='Save & open chat').count()==1
                page.get_by_role('button',name='Show key while entering').click()
                assert page.locator('#api-key').get_attribute('type')=='text'
                page.get_by_role('button',name='Hide key').click()
                assert page.locator('#api-key').get_attribute('type')=='password'
                page.get_by_label('Gemini API key').fill('AIzaFakeTestSecretValue1234567')
                page.get_by_role('button',name='Save configuration').click()
                page.wait_for_function("document.querySelector('#status').textContent.includes('Settings saved')",timeout=9000)
                assert 'configured' in page.locator('#current').inner_text()
                assert not page.get_by_label('Gemini API key').input_value()
                screenshot=os.environ.get('FORGE_SETTINGS_SCREENSHOT','')
                if screenshot: page.screenshot(path=screenshot,full_page=True)
                show('/chat')
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 2'), 'Mobile chat overflow'
                assert page.get_by_label('Response mode').input_value()=='gemini'
                page.get_by_label('Response mode').select_option('demo')
                page.get_by_label('Your message').fill('Hello')
                page.get_by_role('button',name='Send message').click()
                page.wait_for_function("document.querySelectorAll('.bubble').length===2",timeout=9000)
                assert 'Scripted offline demo' in page.locator('.bubble').last.inner_text()
                show('/settings')
                page.get_by_role('button',name='Remove saved key').click()
                page.wait_for_function("document.querySelector('#status').textContent.includes('removed')",timeout=9000)
                assert 'not configured' in page.locator('#current').inner_text().lower()
                browser.close()
                assert not errors,errors
                print('SETTINGS BROWSER PASS: save, default Gemini mode, scripted fallback, no JS errors; no provider calls')
        finally:
            process.terminate()
            try: process.communicate(timeout=4)
            except subprocess.TimeoutExpired: process.kill();process.communicate()

if __name__=='__main__': raise SystemExit(main() or 0)
