# V2 system architecture — implemented boundaries

```text
Public GitHub releases ──┐
Hacker News pointers ────┼─────► Scout + provenance + heuristic triage ──► SQLite
arXiv paper RSS ─────────┤                                               │
Optional YouTube RSS ────┘                                               ▼
                                                                    Human review
                                                                      │ approve
                                                                      ▼
    ┌────────────────────────────────────────────────────────────────────────┐
    │  Reviewed sequential agent bundle, restricted runtime capabilities     │
    │  ResearchAgent (offline or one explicit public query)                  │
    │         │                                                               │
    │  ProductPlanner + V1 ArchitectAgent (questions and testable spec)      │
    │         │                                                               │
    │  DomainBlueprintAgent + reviewed ProductBuilder templates             │
    │         │                                                               │
    │  QA static verifier ──────┬── pass: record artifact + audit run         │
    │                            └── fail: preserve failure, do not mark built│
    └────────────────────────────────────────────────────────────────────────┘
                     │
      ├── index.html (functional research/workbench)
      ├── domain_app.html (sector-aware data capture)
      ├── validation_notebook.html (preserved V1)
      ├── *.json (evidence, plan, bundle, proposed skill, QA)
      └── RUN_REPORT.md (limitations and provenance)
```

## Real capabilities versus proposals

- **Executable stages:** source adapters, dedupe, heuristic opportunity assessment, bounded research, schema planning, static app assembly, QA and auditable state transitions. Invoked directly by trusted Python code.
- **Dynamic agent composition:** `AgentBundleFactory` creates a validated, data-only description from an allowlist; currently the orchestrator executes a **fixed, reviewed sequence**, not arbitrary user-defined graphs or newly written modules. This is intentionally limited for safety and reproducibility.
- **New skills:** `SKILL_PROPOSAL.json` records proposed research procedures and evaluation criteria. It is **not** installed, run, or promoted automatically.
- **Optional AI:** Gemini produces unverified text notes on explicit request only; it does not control tools, install dependencies, generate runnable arbitrary code or publish software.
- **Recurring discovery:** local `watch` operates only while its process/device remains on; it does not create a hosted scheduler.

## Data contracts

- `Discovery`: stable 20-character hash ID, title, sector, original public reference, timestamp, short summary, source type, demo flag, metrics.
- `Assessment`: deterministic triage score, evidence grade, risks and falsifiable use hypothesis.
- `Research` JSON: source record ID, original link, mode, unverified candidate repos, limitations and explicit network error.
- `Plan` JSON: requirements, acceptance tests, open questions, cost assumptions and non-goals.
- `Bundle` JSON: reviewed built-in modules and review/network/code-execution policies.
- `Blueprint` JSON: allowlisted, typed sector fields, no imported/generated functions.
- SQLite tables: `opportunities` (human approval survives upserts), `research_reports` (last report), `pipeline_runs` (passed/failed history with stage list).

## Verification envelope

- Offline tests cover gatekeeping, evidence, sources, storage, blueprint schema, output escaping, compatibility and monitoring dedupe.
- Static QA verifies file structure and basic provenance and safety invariants, **not source correctness, model output quality, legal compliance or deployability**.
- Separate Chromium smoke tests exercised client-side interactions; live navigation was restricted by this execution environment, so rendered-HTML tests were used alongside direct HTTP server tests.

## V3 live-feed recovery and pilot website

Direct `urllib` access requires working DNS and outbound HTTPS. This build environment cannot resolve public hosts; source parsing was not the root failure. `frontier_forge.health` distinguishes DNS resolution from HTTP success; `scan --strict` fails rather than calling an empty scan successful. GitHub/Hacker News fetches use bounded, ordered parallel workers to reduce worst-case serial waiting.

`frontier_forge.bridge` imports a size-limited, schema-validated JSON snapshot of actual GitHub *release metadata* retrieved through a connected GitHub tool. It rejects repositories outside the preconfigured allowlist, mismatched URLs, duplicate entries, unexpected scheme/host and unreasonable record sizes. Imports preserve previous approval decisions, annotate transport, and record a SHA-256 digest of the supplied file. **Digest verifies local bytes, not the authenticity of the upstream JSON.** This is a manual transport workaround rather than a replacement for a running HTTP adapter or an automated cloud feed.

`frontier_forge.website` adds an offline single-file pilot microsite. It uses escaping and browser-local JSON download, without collecting leads or pretending that a concept has been validated. `qa.py` checks for the new artifact and other static controls. The three working HTML views are research workbench, sector experiment tracker, and pilot microsite.

`.github/workflows/live-smoke.yml` optionally checks live feeds on a GitHub-hosted runner with a daily schedule and explicit manual trigger, and uploads diagnostics. Until this code is published and the workflow is run, no external-runner success can be asserted. GitHub Actions quotas and schedule availability are controlled by GitHub.
