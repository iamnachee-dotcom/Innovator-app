# Frontier Forge Local Studio — seven-upgrade implementation plan

**Goal:** A usable zero-required-cost local discovery-to-product studio preserving all V3 adapters and approved builds.

**Architecture:** SQLite is the single state store; never execute untrusted or model-authored code. The local browser console uses CSRF-protected same-origin forms. Generated product HTML is built from reviewed templates; an independent packaging/QA worker validates and hashes exact files. Gemini and outbound services remain optional.

**Seven measurable upgrades:**
1. Append-only evidence entries with source-link and observation distinction; expose evidence count in the dashboard.
2. Repeatable, self-reported baseline comparisons with direction-aware results and false-claim warnings.
3. User-originated product concepts and validated custom field schemas, with gated prototype generation.
4. Independent build verification, deterministic safe artifact manifest and ZIP; no execution of untrusted code.
5. Versioned, human-reviewed skill-performance measurements; retain explicit unverified status.
6. Creator distribution kit (YouTube, Instagram, TikTok, LinkedIn) with drafts only, no API posting.
7. Integrated local web studio and CLI, smoke tests, reproducible end-to-end, docs and GitHub-ready package.

**Security invariants:** no paid integrations mandatory; no secrets logged, stored, or embedded in ZIP; no external service action without explicit opt-in; protect local bind, CSRF, allowed artifact paths, and publication steps. Public deployment requires separate authentication/security work. Never claim measured market demand or actual profit.

**Task order:** add failing tests for each subsystem → implement modules → connect CLI → connect web → rerun entire suite and end-to-end CLI + HTTP checks → ZIP clean extraction + install → document verified/unverified.

**Critical failure modes:** invalid external links, XSS in user fields, path traversal, corrupted ZIP, duplicate experiments, negative/non-finite metrics, unreviewed project execution, CSRF bypass, key leakage, no-network operation.
