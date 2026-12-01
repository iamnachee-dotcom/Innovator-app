# Frontier Forge V7 — verification record

Recorded: 2026-11-30.

- Pre-change V6: `python -m unittest discover -s tests -q` → 91 passed.
- Chat new tests: initial missing module failure; subsequent 9 tests passed after implementation.
- Current complete suite: **100 passed** (zero failures), including fresh clean-package verification.
- `python tools/chat_smoke.py` → passed real local HTTP for two demo turns, CSRF and Origin checks, missing key, persistent history, deletion and bad Host/path.
- `python tools/studio_smoke.py` → passed studio create→approve→evidence→trial→schema→run→export; **38 QA checks**.
- `python tools/chat_browser_smoke.py` → passed Chromium DOM interaction and simulated reload, localhost request bridge, no JavaScript errors. The bridge is necessary because direct Chromium localhost navigation is blocked by administrator policy in this execution environment. CSP same-origin permission checked separately from the real HTTP response.
- `python -m compileall -q frontier_forge` → passed.
- `GEMINI_API_KEY` in build environment → absent. **No live Gemini AI conversation tested.** Gemini API request shape tested with injected fake HTTP transport, not Google's service.
- No public GitHub repository created or hosted Actions workflow executed.
- Local development server cannot safely be exposed as a public hosted service without authentication, HTTPS, rate limits and secrets management.

- Clean release archive extracted to an independent directory; `python -m unittest discover -s tests -q` → **100 pass**, `python tools/chat_smoke.py` → pass, `python tools/studio_smoke.py` → **38 QA checks pass**, `python -m pip install --no-build-isolation --no-deps --target ... .` → pass.
- `tools/live_gemini_check.py --yes-live` without credentials → no calls, exit code 2 (expected safety stop).
- SHA-256 manifest was checked against each ZIP entry.
