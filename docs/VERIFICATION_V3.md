# Frontier Forge V3 verification and live-source truth table

Date: 2026-11-30 UTC. Source code remains local; no repository push has occurred.

| Subsystem | Evidence | Status |
|---|---|---|
| V2 backward compatibility | 41 V2 offline tests preserved in V3 suite | PASS |
| New V3 unit tests | Bridge validation, source health, concurrency, website and SQLite feed audit | PASS |
| Full unit suite | `python -m unittest discover -s tests -q` (55 tests) | PASS |
| Python compile | `python -m compileall -q frontier_forge` | PASS |
| Direct local DNS | `python -m frontier_forge doctor`; 3 public hosts `dns-failure` | BLOCKED BY BUILD ENVIRONMENT |
| Strict local HTTP scan | `scan --repos 1 --hn 1 --arxiv 1 --strict` returns 4, zero imported, 3 warnings | CORRECT FAILURE HANDLING |
| Connected GitHub live reads | `releases/latest` read successfully from 7 repos using connected GitHub; releases named and dated in snapshot; Biopython initial check returned 404, changed sector watchlist to Scanpy | LIVE GITHUB READS VERIFIED |
| Bridge ingestion | `import-snapshot snapshots/github-releases-connected-2026-11-30.json` adds 7 records; repeat import adds zero and preserves built/approved decisions | PASS |
| Product output | Approve source record `ab7123e79f59b1eb7001`; run pipeline, then `verify` | 23/23 STATIC CHECKS PASS |
| Browser interactions | Chromium/Playwright `tools/browser_smoke.py`: workbench tasks/JSON, sector numeric fields/save/delete/import, pilot website JSON download; no JS errors | THREE BROWSER SMOKE PASS |
| Local HTTP | `GET /health` 200, `/` 200, approved `/artifact/<id>/pilot_site.html` 200, unauthorized file path rejected | PASS |
| Gemini actual call | No user key supplied, no billable request made | UNVERIFIED |
| GitHub Actions hosted live-smoke | Workflow file created, but not pushed or run on GitHub runner | UNVERIFIED |
| Market viability / invention | No customer interviews, revenue data or novel implementation proofs | UNVERIFIED |

Notes: The imported GitHub release metadata was read through a connected tool and transferred into a dated snapshot with condensed (non-verbatim) release descriptions. JSON transport identity is not cryptographically signed. Connector access from this conversation is different from autonomous Python HTTP access or future runner availability. No evidence supports claiming that every public feed is presently reachable from the local app. A passing static artifact gate is not a full security audit.
