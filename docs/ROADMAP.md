# Scope and next milestones (truthful inventory)

## V2 implemented and locally tested

- Real repository source and Python package with CLI, local dashboard, SQLite state and 41 offline tests.
- Discovery adapters: GitHub latest releases, HN pointers, public arXiv RSS and optional public YouTube RSS. Live service availability not yet verified in this environment.
- Stable ID deduplication, provenance warning, explainable scoring, persistent human review.
- One optional public GitHub search for alternative **candidates**, without implying proven competitors.
- Auditable sequential research→plan→two functional browser apps→QA pipeline.
- Both V2 HTML applications demonstrated functional add/remove/search/export/import in local Chromium test. One research notebook from V1 remains intact.
- Optional explicit Gemini text-only analysis; test transport was mocked, real credentials unavailable.
- Local opt-in repeated scanning with bounded cadence; no background ChatGPT automation or cloud schedule created.
- Modular, restricted agent bundle descriptor and non-executable skill proposals.

## Not implemented — do not claim finished

- Verified original invention/novelty discovery or real-world market demand forecasting.
- Arbitrary user-defined autonomous agent graphs, automatic creation of *runnable new skills*, self-editing code with safety proof, or independently optimized model prompts.
- Autonomous programming of industry-specific production apps, cloud deployment, payment processing, business acquisition, monetization or authenticated publishing to social platforms.
- Independently reproduced experiments, researcher consensus tracking, comprehensive competitor intelligence, automated copyright/license analysis.
- Live Gemini API usage, Android APK, offline LLM inference, or always-on hosted monitoring.

## Recommended V3 engineering projects (each independently testable)

1. **Real source provenance and retrieval:** source-signed snapshots, cached timestamps, more independent sources, event timelines, paper metadata and conflict detection.
2. **Independent product evaluation:** customer interview repository, competitor evidence with source links, repeatable experiment metrics and baseline comparisons.
3. **Sandboxed build workers:** limited filesystem/process/network permissions; generated code builds only after human review and isolated tests; signed artifacts and rollback.
4. **Reviewed skill evolution:** formal SKILL.md schemas, baseline measures, promotion tests, permission manifests, checksum/version pinning and opt-in installation.
5. **Provider adapters:** policy-compliant YouTube/Instagram publishing via explicit OAuth and user approvals, token quotas and public API compliance.
6. **Deployment:** real authenticated application server, encrypted storage, admin workflow, opt-in budget limits and a hosting cost estimate.

**Promotion rule:** Never claim novelty, scientific truth, production safety, commercial viability or profit unless separately tested and evidenced.

## V3 additions (after this snapshot, subject to final verification)

- DNS and optional HTTPS diagnostic command; strict scan exit status; partial-status handling.
- GitHub connector bridge snapshot import for 7 read-through current release leads; validation and import digest; duplicate suppression and review-state preservation.
- Bounded concurrent GitHub/Hacker News requests.
- Third functional output, an honest responsive pilot microsite with downloadable local JSON brief.
- Optional manual/daily GitHub Actions live-smoke workflow (not yet executed remotely).

**Priority after V3:** an isolated, capability-limited test worker capable of building and measuring small approved user-defined code projects. No automatic deployment or unrestricted skill execution without verified hardening and explicit user consent.

## V5 completed locally (November 30, 2026)

- Approved schema-driven Python/SQLite command-line app generation from bundled reviewed templates, with normal CRUD/search/export/import operations and four working generated tests.
- Pipeline integrated with additional artifact QA checks, tamper-checked source and documentation, two independent ZIP delivery routes, and local dashboard plus CLI commands.
- `verify-code-zip` checks content and reviewed template integrity without extraction or execution. Optional Docker-only sandbox test runner implemented; absent Docker correctly fails closed. **No Docker runtime verification occurred.**
- Local end-to-end import/build/app testing and clean installation passed; see `VERIFICATION_V5.md`.

## Next major work (not currently delivered)

1. A genuinely sandboxed **general code writer** with repo-scoped tool permissions, signed/immutable baseline, dependency controls, secrets broker, rollback and adversarial tests. This requires a viable sandbox environment and cannot be declared safe from local template tests.
2. Research retrieval from independent primary sources, falsifiable experimental evaluation and competitor verification beyond self-annotated links.
3. Live hosted feed runs and independent uptime monitoring; current development container has DNS failure. Publish/test CI on an internet-enabled runner with quota consent.
4. Gemini real-key integration and opt-in cost budgets; actual credentials, quotas, and response quality must be tested on the user's device.
5. Official OAuth publishing integrations, customer discovery tests, secure commercial deployment, privacy safeguards and ongoing auditing.

**Completion criterion is evidence, not a feature label:** release a production autonomous invention agent only after external integration tests, hostile-code isolation, real deployment security review and measured usefulness pass.
