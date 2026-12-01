# Frontier Forge Studio — Local App with Experimental Invention Lab

**Build scope (November 30, 2026):** The existing local chatbot, research tools, source review, approval-gated template builder, and nine skills remain available. This build adds a **bounded Gemini → generated Python source → Docker-only tests → optional repair → checked ZIP** workflow in the browser at `/invent` and via CLI `invent`. A missing Docker runtime stops **before** any model call. This is a local AI coding workflow, not completed autonomous invention or a publicly hosted app.

**Start:** `python launch.py` or `start.bat` / `start.sh` on a computer with Python 3.11+. Set the API key in the existing **Gemini Settings** screen, then select **Invention Lab**. To test generated code, Docker with a locally available `python:3.12-alpine` image is required; otherwise the builder safely refuses to run and charges no provider calls.

**Documentation:** [Autonomous coding design and safety](docs/AUTONOMOUS_CODING.md) · [Example specification](docs/invention-example.json) · [GitHub publishing handoff](docs/PUBLISH_GITHUB.md). The original research-to-template product workflow remains operational without Gemini or Docker.

**Independent verification:** Python unit/HTTP tests, Chrome mobile interface tests, and the earlier Studio+Chat smoke flows are run on the local build. Actual live Gemini, actual Docker execution, public repository creation, production hosting, Android APK and market validation remain separate acceptance gates. Never publish `data/`, private keys or `.gemini-local.json`.

---

# Frontier Forge Studio — Local Release Candidate (0.11.0)

**State:** Locally verified single-user application, not a hosted commercial product or a proof of autonomous invention. Start with `start.bat` (Windows) or `./start.sh` (Mac/Linux); Python 3.11+ is required. Add your Gemini key in the browser Settings page, not in source code.

**Core user workflow:** chat → source-labeled research → save opportunity → inspect → review → explicitly approve → optionally request a **single Gemini data-only app blueprint** and separately apply it → explicitly build → open working browser apps and download verified Python/SQLite source. Model-written runnable code is **never** run on the host. A scripted offline demo is explicitly not an AI model.

**New release safeguards:** a browser model picker from Gemini's key-scoped `models` API (explicit 1 request; manually entered model remains possible), sanitized quota/model/key errors, provider-reported token counts (no invented usage), readiness diagnostics (`/readiness`), user-confirmed private SQLite backup (`/settings`) and offline restore (`restore-data`), a database-process lock, and clearer launch errors.

**Backup:** The Settings download includes private chat/project history **but not the Gemini key or generated outputs**. Keep it private. Close the server before offline restore. From project root: `python -m frontier_forge --db data/forge.db verify-backup private-backup.zip` and `python -m frontier_forge --db data/forge.db restore-data private-backup.zip --confirm-offline`. The previous database is preserved as a separate file. Backups are checksum-verified but **not encrypted or signed**.

**Test at the actual computer:** The owner's earlier Gemini usage does not verify this app's specific provider integration. Open `/settings`, save the key, select or load an available model, deliberately test once, then send a two-turn chat and verify sources/building. **Never paste a key in chat or GitHub.** This environment has no owner key and blocks direct public DNS; live Gemini and public-feed behavior cannot be certified here.

**Publishing:** Source is prepared for a public repo but not published. The optional `publish_github.sh` requires an authenticated GitHub CLI and explicit YES confirmation. Never publish `data/`, secrets or private backups. The server is loopback-only, with no public authentication or TLS. Native Android, public hosting, and unsandboxed general AI code generation are **not provided**.

For detailed historical instructions, see below and `docs/RELEASE_CANDIDATE_HANDOFF.md`.

---

# Frontier Forge Studio — Local MVP (Chat, Research, Review & Build)

**Start here:** [Three-step setup and safety guide](docs/START_HERE.md). Start the app with `python launch.py`, `start.bat` (Windows), or `./start.sh` (macOS/Linux). On first run, the browser now opens **Settings**, where you can paste a Gemini key, choose a model, and continue to chat without editing code. On later launches it opens chat directly. This is a **single-user local app**, not a hosted service or Android APK.

**Verified capabilities:** offline demo chat and Gemini request adapter (provider requires your key), saved and public-feed research, provenance/source inspection where supported, session-scoped explicit review and approval, reviewed template and Python app builds, independent artifact checks, skill catalog and usage budgets. Gemini live requests and direct live feeds still need testing from your own computer. No general autonomous code-writing or production deployment is claimed.

---

# Frontier Forge Studio — Chat Actions Checkpoint (V10 / v0.10.0)

**Current product status: VERIFIED LOCAL PROTOTYPE; NOT A DEPLOYED OR GENERALLY AUTONOMOUS AI PRODUCT.**

**Start:** Python 3.11+ → `python launch.py` → visit `http://127.0.0.1:8787/chat` on the *same* machine. Click **Connect Gemini / Settings** to add your own key from inside the browser; a key is not bundled. You can still run the offline research and build review flow without a key.

## What's new

The chat research view now offers **Inspect GitHub source** (bounded public repository metadata and README check, when the host has network access), **Review for local build** (read-only, shows uncertainty), **Approve this local experiment** (one explicit click), and **Build verified local prototype** (a distinct confirmation). A successful local build links to the existing browser-app and Python-project exports. The chat session and research report scope the action tokens; review tokens expire; source changes and repeated builds are rejected. The verified artifact server also refuses to display a file that changed after QA.

**What the build actually creates:** original template-based research workbench, sector-specific records app, pilot website, and reviewed local Python/SQLite CRUD project. It **does not** produce arbitrary novel applications from a free-form instruction. None of these actions invoke Gemini or execute downloaded code. Live source inspection cannot complete in a Python environment without public internet.

## Acceptance criteria and evidence

- `python -m unittest discover -s tests -q`: all tests should pass (132 in the local release test).
- `python tools/chat_action_browser_smoke.py`: requires optional Playwright and system Chromium; checks the actual research→review→approve→build UI using an HTTP bridge to localhost.
- `python -m unittest tests.test_v10_chat_http -v`: verifies actual localhost approval, build and ZIP download; source tampering is refused.
- `python tools/studio_smoke.py`: verifies the earlier full Studio pipeline.
- `python -m compileall -q frontier_forge`: checks Python syntax.

**Unverified gates:** real Gemini conversation in *this exact release* with your key, live external source lookups from your computer, real-device usability, durable hosting, multiple-user authentication, production threat model/security audit, arbitrary AI coding, autonomous research validation, general market/product success.

**Operational caution:** local-first single-user development software. Never forward port 8787 to the public internet, and never upload `data/` or Gemini keys to GitHub. A locally remembered key is in an owner-private but plaintext settings file. Research links, README text, and model outputs are untrusted material. Approval for a local experiment is not authorization for automatic publication.

**Checkpoint:** This release preserves the V9 research features, V8 easy Gemini Settings, and preceding reviewed builders and nine skill files. See `docs/CHAT_ACTIONS_V10.md` and prior handoff documents for details.

---

# Frontier Forge Studio V9 (v0.9.0) — Research From Chat

**Start:** `python launch.py` (or the Windows/macOS/Linux startup script), then open `http://127.0.0.1:8787/chat`.

**What changed:** The chat interface now includes an explicit research panel. Search local saved technology leads with **zero network calls**, or choose one bounded public GitHub repository search or one arXiv RSS feed request. Results include source URLs, origin labels, limitations, and partial/failed status. Click **Load dated starter signals** for seven captured GitHub release records with clear date/authenticity warnings. Source results can be saved as **unapproved** opportunities in the existing Studio; none are automatically built.

**Gemini is optional.** The new research tools use no model tokens. Only if you check **Include latest research links/snippets** are bounded research excerpts included in subsequent Gemini prompts; they are always treated as untrusted source material. Existing Gemini Settings, chat history, all original V8 studio functions, nine skills, reviewed code generation, audit and security gates remain.

**Read first:** [Research tools, usage, privacy, verification](docs/RESEARCH_TOOLS_V9.md) and [V8 baseline checkpoint / alignment contract](docs/CHECKPOINT_V8_TO_RESEARCH.md).

**Run tests:** `python -m unittest discover -s tests -q`; optional browser check: `python tools/research_browser_smoke.py` (Playwright + system Chromium).

**Limits:** These tools retrieve *source metadata*, not independently inspected full papers/code or proof of market opportunity. Direct public DNS may be blocked in this execution environment. Gemini provider calls and public-service connections have not been newly verified here. This remains a local-only single-user development app, not a publicly hosted service or an autonomous product inventor.

---

# Frontier Forge Studio V8 (v0.8.0) — Gemini Setup + AI Chat + Invention Studio

**Quickest path:** Start `start.bat` on Windows or `./start.sh` on macOS/Linux, or run `python launch.py`. This opens `http://127.0.0.1:8787/chat` on the same computer. Click **Connect Gemini / Settings**, paste your existing key, keep or change the model, and click **Save configuration**. Return to Chat; Gemini is the default mode once a key is configured. No environment-variable editing required.

The key can be held in memory for the session, or optionally stored in a local owner-private **plaintext** file. Real Gemini calls are only made when you send a message, explicitly click **Test connection**, or choose an AI action. The existing discovery, approval, research, code-generation and export workflows remain available from **Open invention studio**.

**Current verification:** Python tests, HTTP integration, and Chromium browser interactions were exercised locally using dummy keys and controlled transports. The actual Gemini service has **not** been contacted from this environment; your own live model test remains the final proof. The app is a single-user Python application, **not an Android APK or public hosted site**.

**Full setup details:** [docs/SETUP_V8.md](docs/SETUP_V8.md). Run `python -m unittest discover -s tests -q` to repeat regression verification. For the optional browser test (Playwright + Chromium), run `python tools/settings_browser_smoke.py`.

---


## Historical V6 baseline (v0.6.0) — local-first research and reviewed code studio

**Ready-to-run local application, not a finished autonomous general-purpose inventor.** Includes earlier V1–V4 features and a reviewed Python code-building worker with independent functional tests. Python 3.11+; no required API key, subscriptions, or Python dependencies. Runs on your own computer and binds **only** to localhost. MIT-licensed original project code; no third-party repo source copied.

## V6 — Skills & low-usage mode (new)

- **Nine original Agent Skills (`SKILL.md` format):** `agent-orchestration`, `research-provenance`, `code-test-debug`, `security-review`, `prompt-efficiency`, `website-design`, `creator-workflow`, `product-validation`, and optional `focus-friendly` (inspired by public ADHD-friendly workflow styles). Each is text guidance; no third-party scripts, plugin runtime, marketplace downloader, or external skill execution is bundled.
- **Progressive skill loading:** list/routing reads only first 2 KB of skill metadata; complete instructions are loaded *only* for selected skills in bounded previews and optional AI prompts. Normal offline pipeline only stores small skill names, not full skill bodies.
- **Optional focus-friendly dashboard view:** a user-controlled toggle shows each project's next action and hides distracting detail. No diagnosis, health connection, behavioral profiling or saved health data.
- **Public-feed cache:** read-only GitHub API, Hacker News JSON, selected arXiv RSS, and public YouTube channel-feed results reuse locally saved responses until TTL expires; repeated data access may avoid a network request. Default TTL 900 seconds; `FORGE_HTTP_CACHE=0` disables it, `FORGE_HTTP_CACHE_TTL=900` adjusts it, and `FORGE_HTTP_CACHE_DIR=data/http-cache` changes storage. The API and host allowlists refuse Gemini and user-authenticated URLs. No stale-cache fallback is used on live errors. A cache hit is not a newly verified live fetch. Malformed public JSON/XML is rejected before caching. Scan/watch output reports per-run cache hits and network calls.
- **AI usage caps:** `--ai` still requires explicit opt-in and a configured key. Input prompts are capped at 2,500 characters, and the default requested maximum output is 450 tokens (previously 850), configurable with `FORGE_AI_OUTPUT_TOKENS` (clamped 128–800). The `prompt-budget` estimate uses characters/4 and is **not actual provider tokenization or a billing statement**.
- **No new required Python packages or fees.** New modules use only standard library. No new third-party code copied. Licensing terms and upstream pointers are recorded in `docs/SKILL_SOURCES_V6.md`.

Try these no-network commands:

```sh
python -m frontier_forge skills
python -m frontier_forge skill-route "build and test an accessible creator website" --focus
python -m frontier_forge skill-context "debug this app" --max-chars 800
python -m frontier_forge focus-plan "ship an approved research tool" --focus
python -m frontier_forge prompt-budget "research a useful robotics tool"
python -m frontier_forge usage
```

The default dashboard has a **Enable focus-friendly view** button. Skill adoption is **inspired by** well-known repositories, not a wholesale installation of their code or permissions. Operating a public-source cache does not fix the blocked DNS of this development environment.

## Run the finished local studio

1. Extract the whole GitHub-ready ZIP.
2. From the extracted top-level directory, double-click `start.bat` (Windows), run `./start.sh` (Linux/macOS), or enter `python launch.py` in a terminal. This starts a local service and tries to open your browser at `http://127.0.0.1:8787`.
3. Click **Start a new invention**, describe your problem and sector; **Approve**, then **Run full agent pipeline**. Expand **Inspect evidence & configure app** to supply evidence, measured trials and 2–8 custom form fields. Download either **Verified Browser Product ZIP** or **Python Code Project ZIP** from the completed project card.
4. To try the **fictional** sample opportunities, run `python -m frontier_forge demo`. For historical **real GitHub release metadata** in the package, import the dated snapshot below. Neither is proof of a viable business.

**No build/install tools?** `python -m frontier_forge serve` starts the same localhost UI, without attempting to launch a browser. The generated `index.html`, `domain_app.html`, `pilot_site.html`, and `validation_notebook.html` also open as independent offline browser files, with local-only storage in supported browsers. Export backups regularly. Stopping the Python process stops monitoring and the localhost studio.

## Seven completed upgrade groups (retained in V8)

| # | Upgrade | Running capability | Explicit limitation |
|---|---|---|---|
| 1 | Evidence provenance ledger | Append source URL, observation and type per project; export JSON | Links are owner-annotated, not independently corroborated |
| 2 | Baseline experiment engine | Measure before/after values and direction-aware percent change; export data | Values are self-reported, not statistically validated |
| 3 | Original-idea and custom app studio | Create local concepts without fabricated sources; after approval, choose validated typed app fields; generate working CRUD/search/import/export UI | A schema-built experiment tracker is not an arbitrary product |
| 4 | Independent build QA and integrity | SHA-256 check of key generated assets, additional QA gates, tamper-aware verified ZIP manifest | Hashes show local integrity; not a signed binary or production security audit |
| 5 | Reviewed skill evolution | Compare candidate against baseline, record version, sample count and human attestation; promote data-only descriptor after positive observed margin | No self-installation, code rewriting or unverified code execution |
| 6 | Creator distribution drafts | Generate separate YouTube, Instagram, TikTok and LinkedIn draft copy with source caveats | Never authenticates, schedules or publishes to accounts |
| 7 | Unified launchable app | Local dashboard, review/approve/build/export actions, CLI, database, hosted-optional smoke workflow, tests and packaging | No public user authentication, cloud deployment or native APK |

The original scout, direct GitHub release/Hacker News/arXiv/optional public YouTube feed adapters, source warnings, bounded concurrency, dated GitHub snapshot bridge, research agent, product planner, reviewed agent bundle, V1 notebook, V2 interactive workbench, sector app, pilot microsite, optional one-shot Gemini analysis and local opt-in monitor remain available.

## Quick commands (from project root)

```sh
python -m frontier_forge --help
python -m frontier_forge demo
python -m frontier_forge import-snapshot snapshots/github-releases-connected-2026-11-30.json
python -m frontier_forge doctor --http
python -m frontier_forge scan --repos 7 --hn 8 --arxiv 2 --strict
python -m frontier_forge list
python -m frontier_forge new --title "Research workflow tracker" --sector Web --problem "Manual research bookkeeping is taking too long."
python -m frontier_forge approve <ID>
python -m frontier_forge evidence <ID> --url https://github.com/microsoft/playwright --note "Unverified possible alternative" --kind alternative
python -m frontier_forge benchmark <ID> --metric task_time --baseline 120 --candidate 90 --unit seconds
python -m frontier_forge schema <ID> schema-fields.json
python -m frontier_forge run <ID>
python -m frontier_forge verify <ID>
python -m frontier_forge drafts <ID>
python -m frontier_forge export <ID> --dest my-review-package.zip
python -m frontier_forge verify-zip my-review-package.zip
python -m frontier_forge code-test <ID>
python -m frontier_forge code-export <ID> --dest my-python-app.zip
python -m frontier_forge verify-code-zip my-python-app.zip
```

The `schema-fields.json` example contains an array of 2–8 field descriptors:

```json
[
  {"key":"workflow","label":"Workflow","type":"text","required":true},
  {"key":"notes","label":"Notes","type":"textarea","required":false}
]
```

## V5 reviewed Python code factory (retained in V8)

An approved project additionally generates `output/experiment-<ID>/code_project/`, containing:

- `forge_app.py` — runnable **local SQLite CRUD application** (`add`, `list`, `list --query`, `update`, `delete`, `export`, `import`) generated from a reviewed Python source template and your validated field schema.
- `app_spec.json` — data-only, 2–8 field product specification; allows text, long text, numbers, dates and optional fields.
- `tests/test_forge_app.py` — four generated behavioral tests (real SQLite persistence, CRUD, search and export/import, rejection of unrecognized fields, required-field handling).
- `CODE_TEST_REPORT.json`, `SOURCE_MANIFEST.json` (in the ZIP) — reviewed source identity, functional-test result and SHA-256 checksums. **A checksum is not a signature.**

The system **will not execute model-written or downloaded code on the host**. Local Python tests run only after bundled template bytes are checked against the installed source. The optional `sandbox-test PATH --image python:3.12-alpine` command is an explicit hardened Docker-only test path for unreviewed projects; it requires Docker and a preexisting local image, with no network and no automatic pulls. **Docker isolation was not tested on this build machine (no Docker executable available), and even a configured container is not a formal sandbox security proof.** Do not use this to run hostile code without additional independent security review.

The separate code ZIP is downloadable from the local dashboard or via `code-export` after the full approved pipeline finishes. `verify-code-zip` checks member allowlisting, approved template bytes and SHA-256 hashes without executing the archive. Static browser apps and the original V1 research notebook remain available unchanged.

This is **schema-guided software generation**, not arbitrary agent-authored programming or automatic production deployment. Human review, experimental acceptance testing, user credentials, commercial rights and deployment still require separate work.

**Important:** Global `--db` and `--output` must appear *before* the subcommand. SQLite defaults to `data/forge.db`, generated outputs to `output/experiment-<id>/`. Neither is stored in GitHub. `watch --interval-minutes 360` runs only as long as you keep that command active; it does not schedule future ChatGPT work.

## Connect Gemini in the app (no terminal key setup)

1. Double-click **`start.bat` on Windows** or run `./start.sh` on macOS/Linux. `python launch.py` is also available. Use Python 3.11 or newer; no extra Python packages are required.
2. The browser opens **Chat** at `http://127.0.0.1:8787/chat`. Select **Connect Gemini / Settings**, or open `http://127.0.0.1:8787/settings` directly.
3. Paste an existing Gemini API key from your Google AI Studio project and choose a model *actually enabled in that project*. The default model label is `gemini-2.5-flash`, not a guarantee that it is currently available to everyone.
4. **Remember on this computer** stores the key in an owner-private `data/.gemini-local.json` file, not in GitHub or the SQLite chat database; the file is **plaintext**, not encrypted. Uncheck to keep the key **only in memory until the studio exits**. The backend never sends it to the browser again. On shared computers, prefer session-only and lock the OS account. `data/` and `.gemini-local.json` are Git-ignored.
5. Choose **Save configuration**. Optionally click **Test Gemini connection (1 API call)** (this uses provider quota; no test request is sent automatically). Select **Open chatbot** to start a fresh live Gemini chat. Once configured, Gemini is the default selection, and prior scripted-demo conversations are not passed to the model.
6. On the Studio home page, use **Run with Gemini (1 request)** for an approved research opportunity. This uses the same saved configuration and never executes AI-generated code.

**Alternative:** `GEMINI_API_KEY` and `GEMINI_MODEL` environment variables still work. When a key is set through the environment, it takes precedence and the Settings screen tells you to change it on the host. CLI `build <ID> --ai` and `run <ID> --ai` use the same saved settings or environment variables. Run `python tools/live_gemini_check.py --yes-live` only when you want to explicitly authorize two real provider calls and have internet access.

**Security boundary:** loopback-only, **single-user development software**, not a secure public server. There is no login or encrypted keyring; operating-system permissions protect saved credentials. Chat history remains plaintext in local SQLite. Never publish `data/`, share a saved-key file, put credentials in an issue, or expose port 8787 on the public internet. Google quotas and charges depend on your Google account; no zero-cost guarantee is made. Live Gemini behavior has **not** been verified against the provider in this build environment.

## Live source status and limits

`doctor --http` checks network connectivity; direct Python DNS/HTTPS is blocked in the current build environment and cannot be fixed from application code. The included GitHub snapshot was collected via a connected GitHub service on **November 30, 2026**, includes seven actual release entries, and is not automatically updated or cryptographically authenticated. Direct adapters work when an ordinary internet-connected computer can access the public APIs and provider rate limits allow them. The optional GitHub Actions daily live-smoke job is supplied but has **not been deployed or executed on a hosted runner**. It may consume a platform quota.

No existing YouTube or Instagram account can be posted to without suitable API/OAuth permissions. Real publishing, authenticated multi-user web hosting, encrypted user storage, arbitrary generated code execution, scientific/market replication, and general autonomous programming are **not implemented**. Treat scores as review priority, not proof of demand, novelty, security or profitability.

## Verification

- `python -m unittest discover -s tests -q` (V1–V4 regressions plus V5 reviewed code worker tests).
- `python tools/studio_smoke.py` exercises CSRF, HTTP creation, approval, evidence, trial, custom schema, three artifact pages, export, traversal rejection, Host validation.
- `python tools/browser_smoke.py output/experiment-<id>` requires **optional developer-only** Chromium + Playwright; checks add/delete/export/import controls on generated apps and JavaScript page errors. No Playwright requirement for ordinary users.
- `python -m compileall -q frontier_forge` syntax-checks the Python modules.
- `docs/VERIFICATION_V5.md` records the most recent checks and unverified claims; the earlier verification files remain as history.

## Security and engineering documentation

Read `docs/ARCHITECTURE_STUDIO.md`, `docs/SECURITY.md`, `docs/ROADMAP.md`, `docs/LIVE_FEED_RECOVERY.md`, `docs/VERIFICATION_V5.md` and `docs/plans/2026-11-30-seven-upgrades.md`. Local browser storage is not encrypted; do not use it for confidential records or protected health data. The server is local-only, not production-hostable without new authentication, TLS, RBAC, backups and security testing. Approval is an explicit action before building, and published third-party skills are never executed as code.

**Project positioning:** You can use Frontier Forge Studio today to research, evaluate, generate reviewed Python/SQLite local CLI apps, and produce browser experiments and creator-ready drafts. A general artificial inventor able to reliably discover novel products, build arbitrary secure applications and prove market demand is a research goal, not a completed claim.
