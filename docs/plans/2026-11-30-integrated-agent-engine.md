# Frontier Forge V2 Integrated Agent Engine Plan

**Goal:** Turn the existing V1 triage notebook into a complete, testable, zero-required-cost local workflow from discovery through bounded research, review, planning, a working interactive prototype, and verification.

**Architecture:** Preserve V1 CLI/SQLite/dashboard functionality; add modular deterministic agents and explicit, optional public-source and Gemini adapters. Every external or generated claim is marked as provisional; generated skills are data-only, not executable extensions.

**Tech:** Python 3.11+ stdlib, SQLite, browser-native JavaScript/CSS, optional Gemini REST. No required paid software or cloud hosting.

**Reference engineering practices:** GitHub `obra/superpowers` skills: `writing-plans` (SHA 4cf0275d88d67aa4ef09f4bbca9970ed6ff74a00), `test-driven-development` (SHA 46838cc9e893c06259e3bdad0fc2425b36242f15), `systematic-debugging` (SHA 62fc752aaef59a8bbed5d305f4cadc60f8ae07ed), `verification-before-completion` (SHA 7d45333cc4a49c57a80df6c1fe2fa777a207afbc). These are engineering process references, not a dependency or copied code.

## Work packages, interfaces, and acceptance tests

- [x] **WP1 — Evidence and alternatives:** `research.py` implements `ResearchAgent.run(record, live=False)` with provenance/caveats and optional bounded public GitHub alternatives. Test offline generates zero requests; candidates don't become validation claims; malformed responses handled.
- [x] **WP2 — Architecture and bundles:** `planning.py` implements `ProductPlanner.run(record, research)` producing traceable requirements, costs, and acceptance criteria. `bundle.py` creates allowlisted declarative stage bundles. Test invariants and no unreviewed dynamic code.
- [x] **WP3 — Database and audit:** extend `storage.py` with `runs` and `research_reports`; preserve V1 migrations and approval gating. Test persistence and rejection.
- [x] **WP4 — Functional prototype:** `product.py` generates real standalone product-validation workbench, editable experiments, checklists, alternatives, local persistence and JSON export. Test output escaping, data behavior and no external scripts.
- [x] **WP5 — Orchestration and quality:** `orchestrator.py` implements `run_pipeline(store, uid, output, live=False, ai=False)` and produces report plus verification artifacts; no external or paid services unless explicitly enabled. Test run success/failure, audit and code execution restriction.
- [x] **WP6 — UI/CLI integration:** add `run`, `research`, `plan`, `bundle`, `runs` commands, and dashboard run/open actions while preserving V1 commands. Test CLI and POST against loopback server.
- [x] **WP7 — Distribution:** update docs, use no-cost GitHub Actions CI, package clean source, reinstall/extract and rerun tests and full smoke demo. Verify every completion claim.

## Non-negotiable boundaries

- Never auto-run arbitrary generated code, install downloaded skills or packages, spend money, publish, or connect credentials.
- Never label unverified sources as proven market demand, novelty, safe code, or confirmed license.
- No claims that free GitHub/API quotas, cloud execution, YouTube/Instagram publishing or Gemini calls have been verified without corresponding test evidence.
- Developer uses approval gates and reviewed, restricted code templates. Explicit provider actions and generated outputs are inspectable.
- Handle untrusted titles, URLs, JSON data, scripts, and file path traversal. Preserve source input references in outputs.

## Verification checklist

- [x] Pre-existing V1 unit tests pass.
- [x] New feature tests observed failing before implementation and passing afterward.
- [x] End-to-end offline CLI workflow imports demo data, approves an item, researches, plans, builds, verifies, and persists audit.
- [x] Generated product opens in browser and provides working controls; no network dependencies.
- [x] GitHub-ready ZIP excludes databases, secrets, build caches and fictional sample generated projects.
- [x] Remaining unsupported production ambitions are disclosed.
