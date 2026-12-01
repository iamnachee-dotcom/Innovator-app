# Frontier Forge V9 research integration — verification record

Date: November 30, 2026. Release version 0.9.0.

## Alignment and immutable baseline
- V8 baseline SHA-256: `365514e9593ae96839b2c75941a3d3ca689939b944dc55b3e18f3d2f6acb4393`.
- V8 clean copy: 108 automated tests passed before changes.
- Scope: explicit source-grounded research **from chat**, with no network/token usage by default; keep 9 skills, settings and original studio workflows intact.

## V9 checks performed locally
- Full Python regression: `python -m unittest discover -s tests -q` → **119 passed**.
- `python tools/chat_smoke.py` → PASSED two persisted scripted chat turns, error isolation, CSRF, origin, path and host checks.
- `python tools/settings_browser_smoke.py` → PASSED setting and removing a dummy key, choosing chatbot mode and no JavaScript errors; **zero real Gemini provider requests**.
- `python tools/studio_smoke.py` → PASSED original approval→evidence→build→export HTTP workflow, **38 artifact checks**.
- `python tools/research_browser_smoke.py` → PASSED Chromium research UI with local snapshot, local query and scripted chat; **zero external requests**.
- Additional eight research module tests verify bounded public GitHub/arXiv source parsing via fake fetchers, error reporting, persisted report isolation and approval protection.
- Additional three HTTP integration tests verify local searches, dated starter import, saved history, session deletion and CSRF/Origin validation.
- Python syntax check: `python -m compileall -q frontier_forge`.

## NOT verified
- Direct GitHub/arXiv public HTTP from this container; DNS constraints remain. Adapter calls were tested with controlled transports.
- Real Gemini calls or actual Gemini token usage/charges in this release (user confirmed prior independent Gemini testing).
- Live cloud deployment or hosted CI; no GitHub repo was created or pushed from this build.
- Independent examination of repository source code, full scholarly papers, third-party rights or market demand.

## Security review notes
- Public lookups are read-only, URL-host restricted and contain sanitized searches (not arbitrary URLs).
- Research snippets are not forwarded to Gemini unless the user ticks an explicit opt-in checkbox.
- Untrusted text is displayed using safe DOM text nodes; no generated code is automatically run.
- Promotion only creates/reuses opportunities while preserving their existing human-review status; it does not build anything.
- The application remains **localhost-only, single-user development software**. Saved API keys and chat history are not encrypted at rest.

For complete feature/operation details see `docs/RESEARCH_TOOLS_V9.md`.
