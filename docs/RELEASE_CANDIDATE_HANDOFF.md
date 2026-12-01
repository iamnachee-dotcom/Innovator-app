# Frontier Forge Studio — Release Candidate Handoff

## Scope / definition of done

**Locally delivered:** One Python 3.11+ installable single-user web application that includes a Gemini chat adapter with in-app API key settings, manual read-only research, source labels, explicit human review and approval, schema-guided local HTML/SQLite application production, product ZIP exports and nine instruction-only skills. Supports an optional single-request Gemini-generated **data-only schema proposal** that is never applied or built without separate approvals. No arbitrary generated source is executed on host.

**Local operations:** Key can be session-only or saved to an owner-only but unencrypted file. Settings model listing makes exactly one user-triggered GET (not verified with a live key here). Per-conversation token counts are recorded only when returned by the provider; totals are not dollar costs. The Settings backup download includes SQLite user data but **not API credentials or generated apps**. Offline restore requires explicit confirmation and refuses to run while the local server holds the database lock. Previous DB preserved before restore.

## Start and operate

1. Install Python 3.11+ (stdlib; no paid APIs needed for offline mode). Extract project; double-click `start.bat` on Windows or run `./start.sh` on macOS/Linux.
2. Open Settings. Paste key. Choose session-only on shared machines or Remember on this computer for owner-private plaintext local file. Use **Find available Gemini models (1 API call)** if unsure, then **Test Gemini connection** (another explicit call). These operations use provider quota. The key is not sent back in status endpoints.
3. Open Chat. Send two genuine Gemini messages, check conversational continuity and the usage status. Select public research sources when necessary; local research costs no provider tokens.
4. Find a signal → inspect source → save as opportunity → review → approve → optionally have Gemini propose form fields (one additional call) → separately apply proposed fields → click Build → QA → download browser/Python ZIP.
5. Click Settings → Download private data backup. Store privately. For restore: close server; `python -m frontier_forge --db data/forge.db verify-backup YOUR.zip`; `python -m frontier_forge --db data/forge.db restore-data YOUR.zip --confirm-offline`. Generated outputs are separate and must be copied separately if needed.

## Repeatable verification

```
python -m unittest discover -s tests -q
python tools/studio_smoke.py
python tools/chat_smoke.py
python tools/release_smoke.py
python tools/settings_browser_smoke.py  # optional Playwright + system Chromium on developer machine
python tools/chat_browser_smoke.py      # optional
python tools/chat_action_browser_smoke.py  # optional
python -m frontier_forge --db data/forge.db readiness
```

The live provider test (`python tools/live_gemini_check.py --yes-live`) explicitly uses two provider requests and never runs without a locally configured key. Use only after consent; account fees depend on Google quotas.

## External acceptance gates NOT verified in this build

- Real Gemini two-turn conversation **inside this exact release**, with actual owner credentials/model availability.
- Live GitHub and arXiv scans on the actual deployment network; direct network DNS is blocked in this execution environment. Dated 2026-11-30 snapshot is a fallback, not fresh data.
- Authenticated multiuser deployment: HTTPS, user identity, secret vault, rate limiting, backups, monitoring and security review are missing. Do not port-forward the local server.
- A native Android package or 24/7 service is not built. Python host is required.
- General-purpose untrusted AI-written executable code, independent market-demand validation, true novelty proof, self-modifying skills, autonomous marketing, payments and publishing remain research/deployment goals. A reviewed template is not a general coding agent. Docker sandbox path is not runtime-verified here.
- New public GitHub repository and hosted GitHub Actions are not created or verified. The connector available in this conversation cannot create repositories. Publish from a computer with authenticated GitHub CLI and verify Actions jobs separately.

## Security notes

Single-user loopback only; CSRF/Origin/Host checks and artifact allowlists, but **no public authentication**. Saved API key file and SQLite data are plaintext and should be kept away from shared devices and cloud sync. Private backups are neither encrypted nor authenticated. Do not use with regulated health records or sensitive customer data. Provider usage counts exclude missing metadata rather than making up token counts. The application does not claim free-tier entitlement or costs.

## Engineering traceability

The 0.10.0 baseline was extracted from `Frontier_Forge_Studio_Local_MVP_GitHub_Ready.zip` and its 135 tests passed. Read `docs/plans/2026-11-30-release-hardening.md` for the implementation spec. Added tests include `tests/test_release_operations.py`, `tests/test_ai_blueprints.py`, and real HTTP acceptance `tools/release_smoke.py`. Core changes: `frontier_forge/chatbot.py`, `settings.py`, `recovery.py`, `readiness.py`, `runtime_guard.py`, `ai_blueprints.py`, `webapp.py`, `settings_ui.py`, `chat_ui.py`, CLI, launch, CI, docs.
