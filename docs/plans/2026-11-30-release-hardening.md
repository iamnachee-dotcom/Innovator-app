# Frontier Forge Studio — Local Release Hardening Plan

Baseline: verified Local MVP 0.10.0 (135 tests). No broad platform rewrite.

## Delivery objectives

1. Track Gemini provider-reported token usage (when present), without recording or exposing credentials; preserve legacy string-returning API.
2. Surface actionable, sanitized provider error classes (credentials, quota, model, server, network) without logging raw provider payloads or retrying billable requests silently.
3. Add explicit, encrypted-key-excluding data backup and offline restore with integrity checks, size ceilings, SQLite validation and a pre-restore rollback copy.
4. Provide a no-network readiness report (DB, settings configuration, output directory; no external verification claims).
5. Make backup/usage reachable through local UI and CLI; maintain human approval and local-only controls.
6. Run unit, HTTP, static checks, and browser acceptance against the clean release package. Document unverified external work honestly.

## Security invariants

- No Gemini key, user database, or user content shipped inside source archive.
- Only explicit users initiate API requests, backups and restores.
- Restore requires confirmation and a stopped app; never restores credentials.
- User content from research is untrusted reference data and may not authorize agent actions.
- Local server remains bound to 127.0.0.1; not a production multi-user service.

## Acceptance and remaining external gates

- No real Gemini call without credentials and explicit request.
- Real model integration cannot be marked verified unless live provider response is observed in this app.
- Public hosting and native Android packaging cannot be claimed without hosting/target-device access.
- Arbitrary model-generated code may not execute on the host outside a reviewed template or isolated sandbox.
