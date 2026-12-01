# Frontier Forge Studio architecture (V4-local scope)

```text
Fixed public-source feeds ─┐
Dated connector snapshots ─┼─> Source normalization ─> EvidenceAgent ─> OpportunityAgent ─> SQLite
Owner-authored local idea ─┘                                                   │
                                                                             │ review/approve
                                                                             v
          ┌──────────────────────────────────────────────────────────────────┐
          │ Review gate; fixed trusted, bounded orchestration                │
          │ ResearchAgent (offline by default) → ProductPlanner              │
          │       → AgentBundleFactory (allowlisted data descriptor)         │
          │       → SchemaBuilder (sector default or reviewed custom fields) │
          │       → original V1 notebook + V2 workbench + sector tracker     │
          │       → pilot website + source ledger + trial ledger              │
          │       → creator drafts + versioned skill measurement             │
          │       → build integrity audit + 34 static QA gates                │
          └──────────────────────────────────────────────────────────────────┘
                                       │
                                       v
                         reviewed, checksummed ZIP export
```

## Trust and status model

A `user-idea` is allowed with an empty `source_url`; there is **no fake external citation** and its evidence score is zero. The evidence ledger stores HTTPS URLs with human-authored comments; no URL is fetched, and adding a link does not imply it is independently true. Baseline measurements are owner-reported arithmetic only. `reviewed=True` on skill trials attests human review but does not verify benchmark methods or install code.

A compiled asset's SHA-256 is rechecked by the independent QA process at export time. The ZIP includes a SHA-256 manifest for every included artifact and rejects extra or tampered files when validated. This is **not a cryptographic signature**, virus scan or remote deployment authorization.

The agent bundle is declarative. Executed agents are pre-reviewed Python classes, not downloaded or AI-generated code. All model requests are explicit opt-ins. The independent builder uses reviewed HTML templates; there is **no arbitrary-code sandbox** and no user-written source execution. The app contains no paid dependencies by default.

## Persistence

SQLite tables: `opportunities`, `research_reports`, `feed_health`, `pipeline_runs`, `project_specs`, `evidence_items`, `experiment_trials`, `skill_measurements`. Source imports are de-duplicated by stable IDs; review states persist across repeated import. Generated workbenches store user notes and records in browser localStorage; JSON backup/export is available. The browser data does not automatically sync with the SQLite engine.

## Cost, performance, and deployment

Python stdlib, SQLite and local HTML require no external services. Network scanning is opt-in, with bounded adapters, timeouts, fixed endpoints and partial-failure status. Connector import works with validated curated GitHub release snapshots but does not turn an external one-time connection into permanent background execution. HTTP server binds only to 127.0.0.1 with local Host/Origin/CSRF checks and a short allowlist for artifact delivery. Do not port-forward, host publicly or treat this as multi-tenant SaaS.
