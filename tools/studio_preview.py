"""Optional local Chromium screenshot of the real running studio, for release review."""
from __future__ import annotations
import argparse
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--db',required=True)
    parser.add_argument('--output',required=True)
    parser.add_argument('--screenshot',required=True)
    args=parser.parse_args()
    port=18882
    cmd=[sys.executable,'-m','frontier_forge','--db',args.db,'--output',args.output,'serve','--port',str(port)]
    service=subprocess.Popen(cmd,cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:
                html=urllib.request.urlopen(f'http://127.0.0.1:{port}/',timeout=1).read().decode()
                break
            except Exception:time.sleep(.1)
        else:raise RuntimeError('Studio failed to start')
        with sync_playwright() as p:
            binary=shutil.which('chromium') or shutil.which('google-chrome')
            browser=p.chromium.launch(headless=True,executable_path=binary,args=['--no-sandbox'])
            try:
                page=browser.new_page(viewport={'width':1380,'height':960},device_scale_factor=1)
                issues=[];page.on('pageerror',lambda x:issues.append(str(x)))
                try:
                    page.goto(f'http://127.0.0.1:{port}/',wait_until='domcontentloaded',timeout=8000)
                    mode='real HTTP navigation'
                except Exception as exc:
                    print('Browser navigation unavailable:',str(exc)[:160])
                    page.close()
                    page=browser.new_page(viewport={'width':1380,'height':960},device_scale_factor=1)
                    page.on('pageerror',lambda x:issues.append(str(x)))
                    page.set_content(html,wait_until='load')
                    mode='HTML-rendered fallback (no real browser URL navigation)'
                assert page.locator('h1').count()==1
                assert page.locator('#create-idea').count()==1
                assert 'Start a new invention' in page.locator('#create-idea').inner_text()
                page.screenshot(path=args.screenshot,full_page=False)
                assert not issues,issues
                print('STUDIO SCREEN PASS:',mode,'screenshot=',args.screenshot)
            finally:browser.close()
    finally:
        service.terminate()
        try:service.wait(timeout=3)
        except subprocess.TimeoutExpired:service.kill();service.wait()

if __name__=='__main__':main()
