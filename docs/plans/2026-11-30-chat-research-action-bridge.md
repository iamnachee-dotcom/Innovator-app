# Chat Research-to-Action Bridge Implementation Plan

**Goal:** Connect explicitly selected evidence-backed research opportunities to a human-approved, cost-free Studio build directly from Chat.

**Architecture:** Keep the V9 research reports immutable. New `chat_actions` services resolve only records selected from a saved report in the same session; they record a single-use review token, then separate approval and build clicks. `source_inspection` fetches bounded, allowlisted public GitHub repository and README metadata, never untrusted instructions or executable code. Existing Store/pipeline remains authoritative; no background AI, provider spend or publishing.

**Tech:** Python stdlib HTTP server, SQLite, unittest, existing browser UI.

## Acceptance and test-first steps

1. Add failing tests for canonical GitHub inspection, untrusted metadata rejection, partial evidence on README failures, and session-scoped inspection persistence and deletion.
2. Implement bounded GitHub repository/README inspection as explicit user-triggered read-only requests with source links and clear verification limits.
3. Add failing tests for report-to-record ownership, read-only review, expiring one-use human approval, refusal of unapproved builds, approved offline builder invocation and status/audit preservation.
4. Implement chat action store and services, reusing `run_pipeline` exactly; no model instructions can call the endpoints without user interaction.
5. Add HTTP tests for CSRF, wrong origin, wrong session, review/approve/build separation and export.
6. Implement safe JSON routes and UI controls. All untrusted data rendered as text, with browser confirmation for approval and builds.
7. Run full regression, HTTP and Chromium interactions; fix any root causes before packaging.
8. Publish reproducible source ZIP and checkpoint with a manifest; explicitly record live-provider limitations.

**Out of scope:** arbitrary code execution, provider-auto agent tool invocation, verified market novelty, public hosting, social account posting, and unattended operations.
