# Live resilience and product factory — Implementation Plan

**Goal:** Diagnose the actual live-feed failure; make real GitHub release data ingestible through a bounded connector snapshot when direct DNS is blocked; add independently runnable live checks and a third functional product output without weakening V2.

**Architecture:** Preserve the stdlib-only CLI, SQLite approvals and existing staged pipeline. Add a strict import boundary for a curated GitHub-release snapshot (never executable), explicit per-source health and a DNS-aware diagnostic CLI; add a responsive static project microsite built from reviewed data. Keep network-free tests deterministic and a separate explicit GitHub Actions live integration job.

**Tech Stack:** Python 3.11+, unittest, SQLite, urllib, GitHub Actions, static HTML/JS.

**Reference engineering skills:** obra/superpowers test-driven-development, systematic-debugging, verification-before-completion (GitHub reviewed 2026-11-30).

**Scope limits:** No arbitrary source execution, unsupported claims of novelty or automatic commercialization, no Gemini key embedded, no paid APIs, no new Python runtime dependencies.

## Tasks

- [x] 1. Reproduce direct DNS failure and record evidence of HTTP adapter failure separately from parsing. Run baseline regression suite.
- [x] 2. Add failing tests for connector snapshot import: accept curated, actual release records; reject oversized/malicious or mismatched records; preserve approvals and source provenance.
- [x] 3. Implement read-only JSON snapshot schema, strict validation and CLI `import-snapshot`; verify red→green.
- [x] 4. Add failing tests for feed diagnostics/strict status (all-zero failure vs partial), implement `doctor`, source health and `scan --strict`.
- [x] 5. Add test of reviewed website generator and end-to-end artifact QA; implement an offline pilot microsite with honest claims and local downloadable brief.
- [x] 6. Add opt-in GitHub Actions live smoke job; keep all offline CI checks.
- [x] 7. Use connected GitHub release endpoint live, create true imported snapshot, perform clean-package install, CLI launch, browser interaction and full test suite; report direct network limit accurately.

## Review focus

- Imported source could be forged: report import boundary as unverified JSON integrity, not an authenticated GitHub assertion.
- GitHub repository and URL mismatch: reject rather than silently re-label.
- Existing approved/rejected/built states: must survive rescan/import.
- No-network environments: no fake successful scans, no stalls, diagnose DNS explicitly.
- Generated websites must not pretend to submit forms or verify a market; download-only action is labeled.

**Remote cloud verification caveat:** The workflow file was created and reviewed, but no GitHub-hosted workflow run was performed. The local network remains DNS-blocked.
