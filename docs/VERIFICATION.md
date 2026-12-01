# Frontier Forge V2 verification record — 2026-11-30

## Reproducible local checks completed in the build environment

1. **Baseline:** copied original V1 source, ran `python -m unittest discover -s tests -q`; initial **16 tests passed**.
2. **Engineering skill inspection:** fetched GitHub `obra/superpowers` SKILL.md files for planning, test-driven development, systematic debugging and verification. Exact inspected hashes recorded in `ENGINEERING_SKILLS.md`.
3. **Red-green feature development:** observed new import-failure tests before creating research/planning/bundle/orchestrator, feed, and domain-app modules; reran the suite on completion.
4. **Final offline suite:** `python -m unittest discover -s tests -v` — **41 tests passed** (source adapters, Gemini fake transport, gatekeeping, persistent run history, offline network isolation, HTML escaping, alternate research, sector schemas, monitor dedupe, CLI compatibility, Node JS syntax checks).
5. **Compilation:** `python -m compileall -q frontier_forge` — passed.
6. **CLI end-to-end:** imported five clearly FICTIONAL records, approved one, executed `run`, then `verify`; **20 static QA checks passed** and an auditable `passed` run was saved in SQLite. Reviewed original V1 notebook preserved.
7. **Developer browser smoke:** `python tools/browser_smoke.py <approved-output-dir>` — both generated apps passed local Chromium/Playwright interaction tests. Workbench: add task, notes and JSON export. Sector app: add record, JSON export, delete and reimport; no uncaught JavaScript errors. Screenshots inspected.
8. **Local HTTP smoke:** loopback `http://127.0.0.1:8791` returned health JSON, dashboard, three approved generated pages. Path traversal and unauthorized artifact names returned HTTP 400. Dashboard POST approve→run and open links were also exercised.
9. **Recurrence:** `watch --runs 1 --repos 0 --hn 0 --arxiv 0` completed one iteration with zero external requests; monitor tests confirmed new-record deduplication and persistent rejected status.
10. **Clean package:** extracted the distribution ZIP into a new directory, ran all **41** unit tests, performed a no-network `pip install . --no-build-isolation --no-deps --no-index --target ...`, verified the two HTML templates were packaged, and ran a fresh `demo` → `approve` → `run` → `verify` sequence. Result: **20/20 QA checks passed** from the installed package.
11. **Negative live-internet test:** `scan --repos 1 --hn 0 --arxiv 0` produced `URLError` and zero imported records. The program reported a source warning and exited with nonzero status instead of making up live data.

## Explicitly not verified

- Access to live GitHub, Hacker News, arXiv or YouTube feeds from the Python runtime here (network restricted), including quotas and uptime. Data parsers and error handling are tested using fixtures/stubs.
- Real Gemini model call, API key permissions, ongoing free usage, actual model response quality or billable costs. Gemini transport behavior was unit-tested through fake responses.
- LocalStorage persistence across a real browser reload using its intended HTTP/file origin; administrative Chromium navigation blocks direct URL navigation in this environment. Separate in-memory script interaction tests and direct HTTP server checks passed. On a user's machine, test storage and backup on the selected browser.
- Production hosting, Android APK compatibility, OAuth social publishing, cross-platform browser coverage, scientific claims, novelty, actual market size, independent code/license reviews, commercial conversion, or profitability.
- Automatic creation/execution of new agent code or autonomous self-improvement; agent module selection and skill proposals are **reviewed declarative data**, not an arbitrary code executor.

## What passing tests prove

The tested repository is a usable **offline-first, approval-gated discovery-to-prototype engine** with functional starter applications and an auditable pipeline. Passing local tests does not prove the broader autonomous invention vision has been accomplished.
