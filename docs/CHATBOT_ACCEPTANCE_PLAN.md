# Frontier Forge Chatbot MVP — Acceptance and handoff plan

**Objective:** Prove a usable, single-user localhost chat inside the existing Frontier Forge Studio. Preserve existing invention workflows. Provide genuine Gemini mode when the owner supplies credentials; distinguish offline scripted demo from a real LLM.

## Architecture

- `frontier_forge/chatbot.py`: persistent two-way chat, strict input validation, provider adapter, optional compact local research context. Never execute model-supplied instructions or code.
- `frontier_forge/chat_ui.py`: accessible, vanilla JS chat UI with clear DEMO/REAL modes; no JS dependencies; text-only rendering.
- `frontier_forge/webapp.py`: localhost-only routes `/chat`, `/chat/status`, `/chat/history`, `/chat/message`; CSRF, Host, Origin, size restrictions inherited from studio.
- `tests/test_chatbot.py`: model request tests with fake transport, persistence, short history, error cases, capability boundaries.
- `tools/chat_smoke.py`: actual local HTTP end-to-end test with two demo exchanges, history readback and security-denial tests.

## Safety and limitations

- Model authentication via `GEMINI_API_KEY` server-side and `GEMINI_MODEL`; secrets never embedded in frontend or committed.
- Chat messages remain in local SQLite, transmitted only to Gemini if the real mode is chosen. Local opportunity summaries enter prompts only if user opts in.
- Real API tests require the user's key, internet connectivity and explicit authorization. A mock proves HTTP encoding and request flow, not model performance.
- Demo mode must visibly label scripted responses. No fallback from failed Gemini to scripted demo.
- No autonomous external tools, credential access, public multi-user deployment, or model-generated code execution in this milestone.

## Gate checklist

- [x] Existing V6 test suite passes before changes.
- [x] New chatbot tests fail before implementation and pass afterward.
- [x] Browser DOM with host-HTTP request bridge renders and sends messages; local persistence survives simulated reload. Direct Chromium localhost navigation remains blocked by the build environment.
- [x] Error handling rejects oversized text, malicious Host/Origin, missing CSRF, invalid session IDs.
- [x] Synthetic Gemini transport tests validate multi-turn contents, key-header-only, caps and error masking.
- [x] Offline HTTP smoke passes and application works with no key in DEMO mode.
- [x] Clean ZIP extraction, install and full tests pass (100 tests; 38 legacy QA checks).
- [ ] Real Gemini response verified on user-authorized internet-connected environment (not possible without key in this build environment).
- [ ] Public GitHub repository created and its hosted CI run passes (requires GitHub repository creation permission).
