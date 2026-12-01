# Reviewed Code Worker V5 Implementation Plan

Goal: convert approved, validated domain schemas into working Python CLI projects and deliver test-verified source packages; prepare a fail-closed optional container worker for future AI-generated code.

Architecture: a deterministic reviewed CLI template is copied byte-for-byte, paired with a validated data-only domain spec. Its source integrity is checked before local functional tests; model-proposed source is never executed on the host. A separate Docker runner can execute arbitrary candidate tests only inside a hardened, read-only, network-disabled container, and refuses to operate without Docker.

Milestones:
- [x] Failing tests for code generation, schema injection, functional CRUD, integrity checks
- [x] Implement deterministic CLI app generator with independent testing
- [x] Failing tests for container runner refusing absent runtime, safe arguments and limits
- [x] Implement optional sandbox test runner, no implicit pulls
- [x] Pipeline, QA, CLI and dashboard integration; generated code export
- [x] Regression tests, clean-install, offline end-to-end execution, docs and package

Acceptance: original V4 tests plus new tests pass; an approved project produces code package that can add/list/search/export/delete typed records; source tampering prevents export; Docker absence must not execute arbitrary candidate Python code; no paid API or live provider required.

Non-goals: arbitrary AI-authored app reliability, cloud production deployment, automatic monetization, self-executing skills, secure multi-user data protection.

**Verification caveat (November 30, 2026):** Docker-only execution path was implemented and its fail-closed path tested with a deliberately unavailable executable. It has not been tested against a live Docker daemon or adversarial code. All in-scope deterministic reviewed-template acceptance tests and clean-install checks passed. The larger autonomous general-coding vision remains open.
