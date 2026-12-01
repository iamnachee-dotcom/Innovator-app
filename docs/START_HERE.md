# Frontier Forge Studio — Start Here

**What you get:** One **local, single-user desktop web application** for Gemini chat, technology research, source-aware opportunity review, explicit approval, and generation of reviewed starter apps and Python/SQLite projects. The basic workflows can run without Gemini or a paid API.

**What this is not:** It is *not* an Android APK, a hosted website, a public multi-user service, or an arbitrary autonomous coder. The offline chat demo is scripted, not a model. Live Gemini responses require your own working key; live research requires normal internet access.

## Start in three steps

1. Extract the ZIP on a computer with **Python 3.11 or newer**. On Windows double-click `start.bat`. On macOS/Linux use `./start.sh` or run `python3 launch.py`. No additional Python packages are needed for the app itself.
2. The browser opens **Connect Gemini** on the first run. Paste your existing API key. Leave the suggested `gemini-2.5-flash` model, or select the model enabled for your account. Choose **Remember on this computer** (plaintext, owner-private local file) or uncheck it for **session-only**. Click **Save & open chat**. You can return to Settings to click **Test Gemini connection (1 API call)** when you want to use a real request. Do not paste your key into a chat message or GitHub.
3. Chat with Gemini or choose the clearly labeled scripted demo. In **Research tools**, use **Load dated starter signals** to work offline. Search a topic, select a lead, **Review for local build**, **Approve this local experiment**, and separately **Build verified local prototype**. Download the result ZIP or the Python source ZIP.

The app's address on **the same computer** is `http://127.0.0.1:8787/chat`. Settings are at `/settings`, the Studio at `/`. Leave the terminal/window running while using it; close it with Ctrl+C or by closing the launcher window.

## A word on privacy and security

- Only listen on loopback (`127.0.0.1`). Do **not** forward port 8787 or publish the server on the internet. There is no account authentication, TLS, or encrypted credentials at rest.
- Saved keys live in `data/.gemini-local.json` with owner-private permissions on compatible operating systems; session-only keys remain in process memory. Do not sync or publish that file. `data/` and `.gemini-local.json` are excluded from release archives and Git by default.
- Gemini requests go to Google only when you send a Gemini chat message, deliberately run a Gemini-assisted research build, or click the single-request connection test. Basic offline research and template building consume zero model calls.
- Public-source descriptions, README content, and model answers are untrusted data. Source leads are *not* verified market demand, a valid license review, or evidence that an idea is original.

## If something goes wrong

- Browser doesn't open? Open `http://127.0.0.1:8787/settings` yourself. If the terminal reports an error, check Python version and whether another app is using port 8787.
- Gemini isn't responding? Go to **Settings → Test Gemini connection** (one real API request), verify your model and API quota, and confirm the computer has internet access. A key that worked in a different app does not prove this instance is connected.
- Research finds nothing? The **Saved** option does not require internet; load the dated signals first. GitHub and arXiv need internet from the machine running this server. An empty result does not prove an invention is new.
- Building fails? Review your approval status, keep the application running, and verify local disk space and write permissions. Never modify generated files and assume previous QA still applies.

## Verifying the distribution (optional)

From the extracted directory:

```bash
python -m unittest discover -s tests -q
python tools/studio_smoke.py
python tools/chat_action_browser_smoke.py  # optional Playwright + Chromium
```

The portable source package includes `SOURCE_SHA256.json`; it records SHA-256 checksums for shipped files. The browser tests are development-only and require Playwright plus Chromium; **the app does not**.

## Before calling it a finished hosted product

A separate deployment project is required for authentication, encrypted key management, TLS, rate limiting, hosted CI, real provider testing, network monitoring and production-grade autonomous code execution. The shipped app is a locally verified MVP, not an unrestricted autonomous invention system.
