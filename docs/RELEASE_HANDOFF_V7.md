# Frontier Forge Studio + Chat V7 — engineering handoff

Date: 2026-11-30. Target: source-available, locally runnable invention studio with a genuine Gemini chat mode after owner-provided credentials. No invented release, hosting, billing or LLM results.

## Read this first

**V7 proves:** A two-way local chat UI backed by SQLite; two successive conversations in offline SCRIPTED DEMO mode; recoverable history; delete-chat; protection against invalid Host, Origin, CSRF, IDs and oversized input; an adapter that generates a correctly shaped multi-turn Gemini REST request (tested with a controlled fake transport); preservation of previous studio functionality in the regression suite.

**V7 does not prove:** A successful live Gemini response, an independently reasoned AI answer, autonomous online research through the chat UI, public user authentication, arbitrary AI code generation, cloud deployment, actual token costs, or a published GitHub repository.

**Critical distinction:** The scripted demonstration is labeled **NOT AI**. Do not describe it as a functioning Gemini chatbot until a real provider reply has been observed and documented.

## Installation and zero-credential proof

1. Use Python 3.11 or newer. Unzip the package into one directory and open a terminal there.
2. Run `python -m unittest discover -s tests -q`.
3. Run `python tools/chat_smoke.py` (real localhost server and HTTP requests).
4. Optional browser test (requires Playwright + system Chromium): `python tools/chat_browser_smoke.py`. This uses a host-HTTP request bridge because the original build environment blocks Chromium's direct localhost navigation.
5. Run `python launch.py`, open `http://127.0.0.1:8787/chat`, select **Scripted offline demo — NOT an AI model**, send `Hello`, then `Show projects`. Refresh to check history. Use **Delete this chat** to erase the conversation from SQLite.
6. Check the studio at `http://127.0.0.1:8787/`. All earlier project actions remain available.

No downloads, external API keys or subscription are necessary for scripted demo or existing local pipelines.

## Prove REAL Gemini (required acceptance gate)

- On the *computer running Python*, configure `GEMINI_API_KEY` and `GEMINI_MODEL` in environment variables (not in code, browser JavaScript, ZIPs or public repositories). Choose a model actually available to your Google AI Studio project. Inspect usage and free-tier entitlements before tests; free or no-charge cannot be guaranteed.
- Run `python tools/live_gemini_check.py --yes-live` to make exactly two explicit live calls with temporary local history, then restart `python launch.py`, open `/chat`, and select **Gemini live AI**. Start a new chat before changing providers.
- Send an open-ended question whose answer is not hard-coded in the demo. Ask a follow-up that refers to its previous answer and a factual question where it should express uncertainty. Confirm it gives distinct responses and uses the conversation context.
- Save a *redacted* verification note: date, model ID, number of successful replies, HTTP status, latency, provider usage counters when available, and a clearly identified, non-sensitive transcript excerpt. Never save or display credentials.
- Repeat after disconnecting network and after clearing the key. The app must display a failure, not substitute a scripted reply.
- If any real request fails, preserve the sanitized status and failure type (400 model configuration, 401/403 permissions, 429 quota, network DNS/TLS, or 5xx). Do not cycle keys, disable safety or silently incur paid usage.

## Seven outstanding delivery gates (ordered)

| Gate | Engineering work | Definition of done | Current state |
|---|---|---|---|
| 1. Public source & reproducible CI | Create `frontier-forge-studio` public GitHub repo, upload entire source, enable tests on push/PR and pin release commit | Public URL, green hosted CI, reviewed LICENSE/security docs | **Not published:** current GitHub tool cannot create new repos |
| 2. Real conversation acceptance | Owner supplies secret in local env, choose supported model, test multi-turn, latency and error recovery | Two successful non-scripted responses and real request metadata | **Blocked until key + reachable provider** |
| 3. Grounded research chat tools | Read-only search of stored releases and cited external docs, user-visible provenance, uncertainty labels, prompt-injection tests | 3 evaluated research queries with checked sources and counterevidence | Not integrated into chat (projects are only optional compact context) |
| 4. Controlled action agent | Agent can propose build plans; explicit approval before code generation or file changes; do not execute arbitrary model code without verified isolation | Audited permission boundaries and isolated tests on every code-producing action | Partly built in studio; not chat-controlled |
| 5. Public-hosting security | Auth and session isolation, TLS, secrets manager, rate limiting, backups, delete/export, logging and threat-model review | Independent security tests, no cross-user access, safe rollback | **Not started:** localhost-only server must not be exposed publicly |
| 6. Reliability and cost evaluation | End-to-end live provider test, token usage metadata, rate-limit behavior, connection/cache metrics, quality/accuracy benchmark | Reproducible report of cost, latency, failures and answer quality | Mock tests only; actual cost not measured |
| 7. User validation and release | 3 test user journeys: question→research→source, idea→approval→build, saved history→export/delete; fix failures | Usability feedback, published changelog, deployment instructions, explicit capability limits | Prototype test only; not commercial release |

The prior V4 **seven upgrade groups** (research, evidence, experiment scoring, code packaging, skills, creator drafts, unified studio) are **not** the same as these remaining completion gates. Those V4 features remain locally implemented; they do not establish a commercially deployable autonomous invention agent.

## GitHub publishing: user action required

The connected GitHub tool can read/write repository content and create branches/commits, but it cannot create a new repository. No public repository was created in this session.

**Option A — simplest:** In the browser visit https://github.com/new; create a **public**, empty repository named `frontier-forge-studio` in the intended GitHub account, without generating a README or license (both are included in this package). Then use Git + GitHub CLI to push the extracted source:

```sh
git init -b main
git add .
git commit -m "feat: release Frontier Forge Studio with chat MVP"
git remote add origin https://github.com/YOUR-USERNAME/frontier-forge-studio.git
git push -u origin main
```

You must have authenticated Git credentials/SSH or GitHub CLI. Replace `YOUR-USERNAME` deliberately; do not use another user's account accidentally.

**Option B — GitHub CLI:** after `gh auth login`, run `bash publish_github.sh` from the extracted project. It runs tests, checks for common secret patterns, then initializes Git and asks `gh` to create/push a public repo in the CLI-authenticated account. This is a **manual script**; ChatGPT has not run it and cannot claim success. Inspect what is being published first.

**After a GitHub URL exists:** check `Actions > Python tests` and the status of the commit. Red CI is a blocker. Never turn on public web hosting for the localhost-only development server.

## Known limitations / ownership decisions

- Only a local single-user app; no login or encrypted chat database. The filesystem owner can access plaintext SQLite data. Use the delete button, and protect the device.
- Only the last eight messages are sent to Gemini (bounded context); all local chat messages remain in SQLite until deleted. Long context may be truncated.
- Gemini `generateContent` is currently a supported REST endpoint; review official API evolution and model deprecations before long-term production deployment.
- Browser smoke uses a Chromium DOM with an HTTP request bridge because direct navigation is blocked in the build environment. The separate localhost HTTP smoke uses real server requests. Neither is proof of remote hosting.
- The read-only project context is **off by default** and must be opted into; enabling it shares selected local project titles/statuses with Google.
- The public-source release does not equal a hosted public service. Multi-user authentication, consent management, billing controls, legal compliance and rate limits must precede online deployment.

## Ready-to-copy next-engineer assignment

> Continue Frontier Forge Studio from the V7 source archive. Do not create a new V8 branch or unrelated features until the **real Gemini conversation acceptance gate** is satisfied. Install the project, run all offline tests, and reproduce `/chat` demo. Use only an owner-provided API key set in the host environment; never request it in chat or commit it. Confirm a real two-turn Gemini reply and record redacted evidence, latency, model and error cases. Then add one read-only research tool with cited source URLs and tests. Preserve approval gates and the V1–V6 workflows. Do not claim a deployment or public repository until its URL and hosted CI are verified. Document any blockers precisely.
