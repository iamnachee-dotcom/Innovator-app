# Frontier Forge Studio verification record — November 30, 2026

**Project baseline:** V3 source copied to V4/local Studio, V3 baseline 55 tests passed before edits.

**Engineering references:** `obra/superpowers` planning, TDD, debugging and verification skills fetched through connected GitHub in previous project work; exact GitHub ref hashes recorded in earlier `docs/ENGINEERING_SKILLS*.md`.

### Verified in local execution environment

- Red phase: new release-upgrade tests failed with missing module imports before implementation.
- Green regression: `python -m unittest discover -s tests -q` → **65 passed** after adding regression cases, including tampering and markup injection.
- Python compilation: `python -m compileall -q frontier_forge` (final release verification rerun separately).
- CLI integrated run: imported **7 dated GitHub release leads** via existing bundled snapshot; generated a separate owner-authored example; explicitly approved; added a source annotation and self-reported baseline 120 versus candidate 90; saved a 4-field reviewed schema; recorded a skill benchmark; built product; verified **34 QA checks**.
- Export: generated reviewed ZIP with **20 checked files**, manifest verified; extra inserted file and modified generated page rejected by tests.
- Chromium/Playwright local HTML: all three apps passed tasks, note edits, record add/delete, JSON export/import, pilot-site brief export, no uncaught page JavaScript errors.
- Local server HTTP: `tools/studio_smoke.py` passed CSRF-negative case, create, approve, annotate, benchmark, schema, build, artifacts, verified ZIP download, traversal rejection, invalid-host rejection.
- Credential isolation: no user Gemini key provided or actual provider request made.

### Not verified or not implemented

Direct public DNS/HTTPS remains blocked on the current build runtime; a one-time connected GitHub retrieval is not proof direct feed works from this container. The GitHub Actions hosted workflow has **not** been run or deployed. No live social posting/OAuth, public hosting, multi-user auth, arbitrary code-execution sandbox, production security audit, customer interviews, independent scientific replications, actual payers/revenue, or guaranteed originality. App static checks are not a substitute for third-party security review. Skill improvements are self-reported benchmark arithmetic, not independently established optimization.
