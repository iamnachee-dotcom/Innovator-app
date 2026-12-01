# Frontier Forge Studio V8 — Engineering handoff

**Canonical source:** `Frontier_Forge_Studio_V8_Easy_Gemini_Setup_GitHub_Ready.zip`.

**Start:** Python 3.11+, run `python launch.py` (Windows `start.bat`, Linux/macOS `./start.sh`), open `http://127.0.0.1:8787/chat`, use the `/settings` GUI. No external Python dependencies for ordinary use.

**Main modules:** `frontier_forge/settings.py` local/server-owned credentials (persistent or ephemeral), `settings_ui.py` onboarding HTML, `webapp.py` loopback routes and settings, `chat_ui.py` chat form, `chatbot.py` model transport and SQLite history, `orchestrator.py` approved research/build pipeline, `cli.py` CLI AI configuration reuse.

**Safety constraints:** loopback-only; Host, Origin and CSRF checks; no keys returned to browser from config GET; no key committed, stored inside source or sent to chat history. Persistent key is **not encrypted**; use user-owned OS file. No code execution from model or public skill text. Generated static apps and reviewed Python templates still have approval/QA gates. Public deployment requires a separate authentication and secrets design.

**Verification:** see `docs/RELEASE_VERIFICATION_V8.md` and repeat `python -m unittest discover -s tests -q`, `python tools/chat_smoke.py`, `python tools/studio_smoke.py`. Browser check needs optional Playwright + system Chromium: `python tools/settings_browser_smoke.py`.

**Future work, in priority order:** (1) owner proves real model response with Settings test and two original chat turns; (2) attach read-only cited research tools to chat behind explicit opt-in; (3) formal action approval cards for build actions; (4) local secrets manager or OS keyring integration; (5) independent security/availability/cost evaluations; (6) multi-user production hosting on separate authenticated backend, if desired; (7) user validation and release. Do not call the codebase a fully autonomous inventor or public-ready chatbot until these gates are genuinely proven.

**GitHub:** connected GitHub service currently cannot create new repositories. No repository was created or pushed. On your machine, run `publish_github.sh` after inspecting the code, or manually create an empty public repo at https://github.com/new and push the source. Check hosted CI before claiming it works outside the local environment.
