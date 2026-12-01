# Frontier Forge Studio Local MVP — Verification Record

Release date: **2026-11-30**. Current package version: **0.10.0**. Exact deliverable: Python 3.11+ **single-user local browser application**. No remote deployment or Android APK.

## Locally observed tests

- `python -m unittest discover -s tests -q` — **135 tests passed**.
- `python tools/studio_smoke.py` — **passed**: create idea, approve, attach evidence, record measurement, configure app schema, run pipeline, serve three generated apps, download two verified ZIPs, 38 artifact quality checks.
- `python tools/chat_smoke.py` — **passed**: local chat, two persisted scripted-demo turns, CSRF and Origin denial, unconfigured Gemini does not produce fake reply, session deletion, host/path denial.
- `python tools/chat_browser_smoke.py` — **passed**: browser scripted conversation, fresh-document history restoration, separate provider histories, explicit error without Gemini key.
- `python tools/settings_browser_smoke.py` — **passed**: mobile-width layout, password visibility control, local key save/removal, configured provider selection, scripted demo, no JavaScript errors. Uses a fake key and makes no provider request.
- `python tools/research_browser_smoke.py` — **passed**: dated signal import, local research, explicit review control, no automatic build, scripted chat.
- `python tools/chat_action_browser_smoke.py` — **passed**: explicit research → review → approve → build → ZIP links without model requests.
- `python -m compileall -q frontier_forge launch.py` — **passed**.

**Browser test boundary:** Browser scripts exercise Chromium-rendered JavaScript using a localhost HTTP request bridge, because direct browser navigation is restricted in this development environment. The app's real localhost HTTP endpoints are tested separately; this is not a public hosted-browser test.

## In-scope, demonstrated features

Local first-run onboarding, optional Gemini credentials entry without terminal edits, reviewable source leads, local/offline signals, two-message scripted conversation with persistence, independently gated local builds, artifact integrity checks, source ZIPs, nine skill instruction files, and caching/usage controls from earlier checkpoints.

## Not established by these tests

A live Gemini response from this packaged version, direct GitHub/arXiv network access on the user's computer, public hosting, production authentication or encrypted credential storage, Android APK, arbitrary AI code writing/execution, market validation, monetization or unattended autonomous invention.

## Handoff instructions

Read `docs/START_HERE.md` first. A real provider test requires the owner to supply the Gemini key in Settings. The ZIP does not contain API secrets or a database. Before publishing or exposing the service to anyone else, complete a production security and deployment plan. Public GitHub repository creation has not been executed by this build environment.
