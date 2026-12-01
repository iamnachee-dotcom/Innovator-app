"""Optional browser interaction smoke test (requires playwright and Chromium).

Usage: python tools/browser_smoke.py output/experiment-<id>
Does not navigate to external websites or use the Gemini API.
"""
from pathlib import Path
import argparse
import json
import shutil
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, help="An approved opportunity output directory")
    parser.add_argument("--screenshots", type=Path, help="Optional directory for PNG screenshots")
    args = parser.parse_args()
    with sync_playwright() as p:
        executable = shutil.which("chromium") or shutil.which("google-chrome")
        browser = p.chromium.launch(headless=True, executable_path=executable, args=["--no-sandbox"])
        try:
            with TemporaryDirectory() as tmp:
                for name in ("index.html", "domain_app.html", "pilot_site.html"):
                    page = browser.new_page(viewport={"width": 1280, "height": 900}, accept_downloads=True)
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.set_content((args.directory / name).read_text(encoding="utf-8"), wait_until="load")
                    if name == "index.html":
                        initial = int(page.locator("#count-total").inner_text())
                        page.locator("#new-task").fill("Browser smoke task")
                        page.locator("#add-task").click()
                        assert int(page.locator("#count-total").inner_text()) == initial + 1
                        page.locator("#notes").fill("Browser smoke research note")
                        with page.expect_download() as download:
                            page.locator("#export-json").click()
                        target = Path(tmp) / "research.json"
                        download.value.save_as(target)
                        data = json.loads(target.read_text())
                        assert any(t["text"] == "Browser smoke task" for t in data["tasks"])
                        assert data["notes"] == "Browser smoke research note"
                    elif name == "domain_app.html":
                        for i, control in enumerate(page.locator("#fields input,#fields textarea").all()):
                            control.fill(str(i + 1) if control.get_attribute("type") == "number" else "Test value " + str(i))
                        page.locator("#add-entry").click()
                        assert page.locator("#count").inner_text() == "1"
                        with page.expect_download() as download:
                            page.locator("#export-entries").click()
                        target = Path(tmp) / "entries.json"
                        download.value.save_as(target)
                        data = json.loads(target.read_text())
                        assert len(data["records"]) == 1
                        page.locator("#rows button").click()
                        assert page.locator("#count").inner_text() == "0"
                        page.locator("#file-import").set_input_files(str(target))
                        page.wait_for_timeout(100)
                        assert page.locator("#count").inner_text() == "1"
                    else:
                        assert page.locator('#download-brief').count() == 1
                        with page.expect_download() as download:
                            page.locator('#download-brief').click()
                        target = Path(tmp) / 'pilot-brief.json'
                        download.value.save_as(target)
                        data = json.loads(target.read_text())
                        assert data['status'].startswith('experimental concept')
                        assert data['title']
                        assert 'downloaded locally' in page.locator('#feedback').inner_text()
                    if args.screenshots:
                        args.screenshots.mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=str(args.screenshots / name.replace(".html", ".png")), full_page=True)
                    assert not errors, errors
                    print(name, "PASS — interactive controls, JSON output and no JavaScript page errors")
                    page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
