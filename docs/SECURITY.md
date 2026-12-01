# V2 security and costs

**Trust boundary:** all inbound feed, repository, paper, title, URL, summary and optional LLM text is untrusted. Not an authenticated multi-tenant server.

- **Network:** read-only adapters use fixed GitHub, HN, arXiv RSS and YouTube RSS endpoints, bounded timeouts and data sizes, no private/authenticated scraping. User-supplied YouTube IDs are validated before URL construction. `research --live`/`run --live` makes one additional public GitHub search. No network in normal `demo`, `run` or `build`.
- **Permissions:** no subprocess tool access from feed or Gemini text, no downloaded packages, no execution of model-authored or downloaded Python on the host, no self-installing agents. V5 executes **only byte-verified bundled Python code in functional tests**; unreviewed project tests require a separate Docker-only path and do not fall back to host execution. Generated HTML uses pre-reviewed templates and browser-local JavaScript only. No credentials are embedded in outputs.
- **Human control:** approved or built record required for pipeline. Rejected items cannot run until reapproved; status persists across scans. Business publication, spending and account actions are absent.
- **Local server:** binds to 127.0.0.1, checks Host and Origin, requires CSRF token for writes, and uses no-store, nosniff, frame-deny and restrictive CSP headers. It is still a local developer server lacking user authentication, TLS, RBAC or brute-force/rate protection. Never port-forward or deploy it publicly.
- **Artifact serving:** only approved filenames under a validated 20-hex-ID subdirectory are served to built records. Path traversal and arbitrary file serving are prohibited.
- **HTML:** imported source text is HTML-escaped or embedded as escaped JSON (`<` encoded); dynamic user content is inserted using `textContent`, not HTML. Browser data import has size and schema bounds.
- **Spreadsheet exports:** CSV output quotes fields and neutralizes leading formula characters to reduce spreadsheet formula-injection risk. Exported content still should be reviewed before use in office software.
- **Secrets:** Gemini key only from a local environment variable and explicit `--ai`; do not commit/paste it. The model ID is validated. Adapter tests stub responses; quota/billing/model entitlement cannot be certified here.
- **Privacy:** generated standalone HTML stores notes/records in that browser's localStorage, when permitted. No remote upload. Exported JSON/CSV should be handled as private files. Do not enter protected health information or confidential credentials. No encryption at rest is provided.
- **Commercial:** MIT applies to code in this project only. No third-party repo is copied into it. Check upstream licenses, patent issues, API terms, scientific claims, and actual customer demand independently.

## Open gaps before public release

Authentication, encrypted storage, least-privilege cloud hosting, secrets vault, license scanner, third-party dependency validation, supply-chain audits, model/output evaluations, sandboxed code generation, per-user spending/rate limits, continuous security monitoring, resilience tests, legal review and explicit data retention controls.

## V3 additions

- Strict connector snapshot import: exact watchlist repo-sector pair and release URL host/path; 1 MB size limit, 30-record limit, duplicate rejection, no arbitrary imported URLs fetched or executed. The content is **not cryptographically authenticated**; a SHA-256 digest checks local file identity only.
- Read-only direct feed health, captured in SQLite. Direct GitHub and Hacker News requests now use fixed bounded thread pools; no user-provided URLs or untrusted code sent to subprocesses.
- Pilot microsite: escaped source text and script-safe JSON, no remote scripts, no form collection; browser downloads a plain JSON concept brief locally.
- GitHub Actions live-smoke (if published) needs only read permissions and no secrets. GitHub-hosted execution has **not** been verified.

## V5 reviewed Python builder and container boundary

- **Host execution is constrained:** `code_project/forge_app.py`, its tests, and test package init are byte-checked against the installed V5 reviewed templates before `subprocess` runs four local `unittest` cases. Model output and externally fetched code cannot replace these templates without a failed integrity check.
- **Build/export:** the CLI/dashboard re-run artifact checks before delivering code; code export repeats the functional tests immediately before creating a bounded, allowlisted ZIP. `verify-code-zip` checks the package contents and template bytes without executing ZIP source. README instructions are also regenerated and compared. Checksums are **not signed** and the runner is not a production security audit.
- **Docker path:** the optional `sandbox-test` uses an existing image only, read-only mount, dropped capabilities, no network, resource limits and no host fallback. Container isolation depends on Docker host configuration and has not been demonstrated in the current execution environment. Docker is not installed here. Avoid feeding hostile code or secrets into Docker without additional hardening review.
- **No public hosting:** the Python data CLI uses local SQLite without encryption; the dashboard has no multiuser authentication or remote network access by design. Never store patient records, secrets or confidential third-party content.
- **Remaining controls:** full code generation needs stricter sandboxing, a reproducible dependency environment, malicious prompt tests, supply-chain checks, explicit per-action grants, authenticated deployment and measured agent evaluation before production use.
