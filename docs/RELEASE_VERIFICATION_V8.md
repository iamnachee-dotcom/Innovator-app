# Frontier Forge Studio V8 — Independent local verification

Date: November 30, 2026. Baseline: V7, 100 tests passing before V8 changes.

## Verified locally

- `python -m unittest discover -s tests -q`: **108 passed**.
- `python tools/chat_smoke.py`: **passed** localhost HTTP chat, CSRF, origin/host checks, 2-demo-turn history, fail-no-fallback and deletion.
- `python tools/studio_smoke.py`: **passed** full create/approve/evidence/trial/schema/run/3 apps/2 verified exports; **38 QA checks**.
- `python tools/settings_browser_smoke.py`: **passed** settings save, masked key not reflected, Gemini default after configuration, demo chat, remove key, zero JS errors. Browser used a host HTTP bridge because browser localhost navigation is blocked here.
- `tests/test_easy_settings.py`: saved key survives restart, owner-private permissions on POSIX, environment override, in-memory-only mode, symlink rejection, restrictive file permissions, mock-transport Gemini chat, and approved AI research pipeline.
- `tests/test_settings_http.py`: actual localhost server settings and CSRF/origin validation.
- `python -m compileall -q frontier_forge tools`: passed.
- Source secret-signature check (common real-key prefixes): passed.

## Explicitly not verified

- No real Gemini API request or response. The user has previously tested Gemini elsewhere; this application still needs a voluntary owner test with their key and supported model.
- No live public-feed access from this restricted build environment, hosted deployment, Android APK, internet-facing production security, multiuser permissions, arbitrary code generation or authenticated social-media posting.
- Saved Gemini key is a local plaintext credential protected by OS file permissions, not encrypted or stored in an OS keyring.

## API UX acceptance

1. Launch the app; browser opens `/chat`. Click the Settings link, paste a key, set model and choose session-only or remember on computer.
2. Save does not call Gemini. Status responses never include key. Optional Test button calls Gemini exactly once when invoked.
3. Fresh chat selects Gemini automatically when configured. Each send makes one provider call with bounded context/output.
4. Studio `Run with Gemini` uses the same credential store for a single opt-in research call; Gemini output is a draft, not autonomously executed code.
5. The configured key can be removed and is not included in public ZIP export or Git commits under the default ignored `data/` directory.

## Next owner acceptance

On an internet-connected computer, use the Settings screen with your own Gemini key, click Test connection once, then send two original prompts in a new Gemini chat and verify useful contextual replies. Do not paste or upload keys to ChatGPT or GitHub. Record only redacted result, provider model, latency and non-sensitive notes.
