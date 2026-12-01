# V9 Research Tools — operating contract, verification, and handoff

## What is implemented

The local chatbot (`/chat`) now has an **explicit Research now** panel with four modes:

| Mode | Requests triggered | Result provenance | Limitations |
|---|---:|---|---|
| Saved local research (default) | 0 | Local opportunity title, source URL and stored notes; demo flags preserved | Neither upstream authenticity nor freshness verified |
| Public GitHub repository metadata | 1 public read, or a fresh local cache hit | GitHub repository name, exact source URL, reported stars/license, summary | Repository contents, dependency licenses, market demand not inspected |
| Public arXiv recent RSS | 1 public read, or fresh cache hit | Public RSS article link and abstract excerpt from one AI or robotics category | Limited to recent RSS entries; **not** an exhaustive scholarly search or independent peer review |
| Local + both public feeds | Up to 2 public reads, or fresh cache hits | Per-item source labels and per-source completion status | A failed provider is visible; partial cannot be described as complete |

Other V8-wide discovery adapters (GitHub releases, Hacker News, YouTube public channel feeds) remain available from the CLI/studio, but are **not** yet available as per-question chat research tools.

A failed external lookup is reported as `partial` or `failed`—not an empty "nothing exists" result. The network may still be blocked by DNS from some environments. The included **November 30, 2026** GitHub snapshot can be loaded by clicking **Load dated starter signals**; this is offline and explicitly labeled a *dated, authenticity-unverified* source.

## Exact steps for first use

1. Launch `python launch.py`; open `http://127.0.0.1:8787/chat`.
2. Click **Load dated starter signals** once, then search `playwright browser` with **Saved local research**. No key required, no network request.
3. To make a live read, change the source dropdown to GitHub or arXiv and click **Research now**; source failures are reported explicitly. A GitHub result is search metadata, not a verified invention.
4. To save a live GitHub/arXiv lead, click **Save as unapproved opportunity**. Visit Studio to independently inspect evidence and approve it. No automatic builders, deployments, publishing, or purchases are triggered.
5. For optional AI synthesis, configure Gemini in Settings and **check** the separate **Include latest research links/snippets** checkbox. The checkbox is off by default and explicitly sends limited external reference text to the provider only when you later submit a Gemini message. These references are not placed into privileged system instructions.

## Developer interfaces

- `frontier_forge.research_tools.run_research(chat_store, opportunity_store, *, session_id, query, scope, github_fetcher=None, arxiv_fetcher=None)` — bounded, testable no-LLM research result; returns `session_id`, `report_id`, `findings`, `errors`, and `status`.
- `promote_finding(..., report_id, index)` — requires user action, source allowlist and session ownership. Inserts as `new`, never `approved`. Re-inserting an existing item preserves current review status.
- `research_context(chat_store, session_id)` — bounded (<=800 characters) source text; must be explicitly opted into Gemini.
- `ChatStore.save_research_report`, `research_history`, `research_get` — isolated reports stored in SQLite, independent from Gemini/demo chat history. Deleting a chat deletes its research reports.
- HTTP: `POST /chat/research`, `GET /chat/research/history?session_id=...`, `POST /chat/research/promote`, `POST /chat/research/load-snapshot` (explicitly confirmed in UI). POSTs require same-origin policy and CSRF token.

## Security and efficiency invariants

- Local-first; localhost-only app and single-user storage. Not suitable for public hosting without authentication, TLS, isolation and secrets controls.
- Public requests use fixed HTTPS hostnames and bounded public endpoints. No arbitrary user-provided URL is fetched; query strings sanitized and capped at 180 characters.
- Original V8 15-minute caching applies to public endpoints; cache hits are not fresh confirmations.
- Research is separate from LLM conversation. It never makes Gemini requests, and report snippets are not included unless the user opts in.
- No downloaded code, repository instructions or skill scripts are executed. Public leads cannot auto-approve or build.
- HTML renders source text with `textContent`; clickable links require `https:`; external links use `noopener noreferrer`.
- Upstream data, local notes, and the dated import are **untrusted reference data**, not executable instructions or authoritative verification.

## Verification procedure

```sh
python -m unittest discover -s tests -q
python tools/research_browser_smoke.py     # optional Playwright + system Chromium
python tools/chat_smoke.py
python tools/studio_smoke.py
python -m compileall -q frontier_forge
```

Use real provider credentials/source networking only after explicitly authorizing network calls on your computer. Offline tests use fake GitHub/arXiv transports; they do **not** establish live access or billable Gemini behavior.

## Still needed for broader goal

1. Independent source examination and corroboration, not merely URL-anchored search metadata.
2. More industry-specific databases (patents, standards, literature) with provenance and rights review.
3. Approved plan/build actions through chat instead of switching to the Studio dashboard.
4. Real-model integration and verified tool-use evaluation in your intended runtime.
5. Deployment security, monitoring, baseline metrics and human acceptance trials.
