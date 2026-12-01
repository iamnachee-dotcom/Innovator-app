"""Mobile Chromium smoke: the Invention Lab submits safely; no model calls."""
from __future__ import annotations
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as folder:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        proc=subprocess.Popen([sys.executable,'-m','frontier_forge','--db',str(Path(folder)/'forge.db'),
              '--output',str(Path(folder)/'out'),'serve','--port',str(port)],cwd=ROOT,
              env={**os.environ,'GEMINI_API_KEY':'','GEMINI_MODEL':''},stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for i in range(80):
                try:
                    with urllib.request.urlopen(base+'/health',timeout=.3):break
                except OSError:time.sleep(.05)
            else:raise RuntimeError('server unavailable')
            with urllib.request.urlopen(base+'/invent') as resp:html=resp.read().decode()
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
                page=browser.new_page(viewport={'width':390,'height':790})
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                def bridge(path,opts):
                    req=urllib.request.Request(base+path,data=opts.get('body','').encode() if opts.get('method','GET')=='POST' else None,
                          method=opts.get('method','GET'),headers={k:v for k,v in opts.get('headers',{}).items() if k.lower() in ('content-type','x-csrf-token')})
                    try:
                        with urllib.request.urlopen(req,timeout=8) as res:return {'status':res.status,'text':res.read().decode()}
                    except urllib.error.HTTPError as e:return {'status':e.code,'text':e.read().decode()}
                page.expose_function('__host',bridge)
                shim='''<script>window.fetch=async(path,opts={})=>{let r=await window.__host(path,opts);return {ok:r.status>=200&&r.status<300,json:async()=>JSON.parse(r.text)}};</script>'''
                page.set_content(html.replace('<script>',shim+'<script>',1),wait_until='domcontentloaded')
                assert page.get_by_role('heading',name='Invention Lab').count()==1
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 2'), 'horizontal overflow on mobile'
                page.locator('#name').fill('Invented task tracker')
                page.locator('#goal').fill('Help a local team create and review task records without cloud access')
                page.locator('#acceptance').fill('Create a task\nFind a saved task')
                page.locator('#confirm').check()
                page.locator('#go').click()
                page.wait_for_function("document.querySelector('#status').textContent==='needs-sandbox'",timeout=9000)
                assert '"model_calls": 0' in page.locator('#details').inner_text()
                assert not errors,errors
                shot=os.environ.get('FORGE_INVENT_SCREENSHOT')
                if shot:page.screenshot(path=shot,full_page=True)
                browser.close()
            print('INVENTION BROWSER PASS: mobile layout and explicit no-Docker fail-closed; 0 model requests')
        finally:
            proc.terminate()
            try:proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.communicate()

if __name__=='__main__':raise SystemExit(main() or 0)
