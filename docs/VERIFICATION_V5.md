# Frontier Forge V5 verification record — 2026-11-30

## Scope

V5 augments the tested V4 local invention studio with reviewed schema-to-Python app generation. It **does not implement arbitrary AI-authored software production or publicly hosted services**.

## Checks executed in this session

- Full `python -m unittest discover -s tests -q`: **77 tests passed**, no failures; includes V4 regression and V5 template, schema rejection, tamper rejection, export verification, Docker-missing fail-closed, CLI and pipeline checks.
- `python -m compileall -q frontier_forge`: completed successfully.
- `python tools/studio_smoke.py`: **HTTP pass**, create → approve → evidence → metric → custom schema → run → three HTML apps → two downloadable verified ZIPs; malicious Host, missing CSRF, traversal attempts rejected. **38 artifact checks passed**.
- Source installed from local project into a fresh `--target` directory with `pip install --no-index --no-deps --no-build-isolation`: templates accessible from installed package and V5 CLI commands registered.
- Clean-installed CLI end-to-end: `new` → `approve` → `schema` → `run` → `verify` → `code-test` → `code-export` → `verify-code-zip` → `export` → `verify-zip`, then inserted a real record into the generated SQLite application. Both archive validators returned `valid: true`, quality gate **38 checks**.
- A second reviewed demo generated the Frontier Technology Signal Tracker from a four-field user-authored schema, then verified product ZIP and code ZIP.
- `python tools/browser_smoke.py ...`: **all three apps passed** in local Chromium interaction tests, including notes, task add, JSON backup export, sector record create/delete/import, pilot brief download, and no uncaught JavaScript errors.
- `python -m frontier_forge doctor --http`: **exit code 3**, local DNS failed for `api.github.com`, `hacker-news.firebaseio.com`, `rss.arxiv.org`; direct live internet connectivity remains unverified in this environment. Existing dated GitHub snapshot bridge remains available.

## Claims not established

- A working Docker daemon, container safety versus hostile code, live Docker test execution or autonomous arbitrary Python generation.
- A real Gemini API request, public social OAuth posting or published GitHub Actions run.
- Independent scientific findings, market demand, novel invention or realized business revenue.
- Cloud hosting, secure multiuser authentication, data encryption, Android APK, human-free production deployment.
- Cross-Python-version verification; local tests ran on Python 3.13, and CI is configured for 3.11 and 3.13 but has not been executed on GitHub for V5.

## Deliverables

- GitHub-ready source package
- Offline browser-app bundle with research files
- Independently tested Python/SQLite CLI app source ZIP
- Reproducible 4-field demonstration and reviewed engineering documentation

**Security note:** run the generated Python app only on systems you control; local SQLite records are unencrypted. Checksums are not signatures, and self-reported evidence is not independently validated.
