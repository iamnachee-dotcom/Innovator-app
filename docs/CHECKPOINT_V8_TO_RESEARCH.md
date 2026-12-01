# Frontier Forge checkpoint — V8 frozen before research integration

Date: 2026-11-30 (local project date).

## Immutable baseline
- Original source release: `Frontier_Forge_V8_Frozen_2026-11-30.zip` (delivered separately).
- SHA-256: `365514e9593ae96839b2c75941a3d3ca689939b944dc55b3e18f3d2f6acb4393`.
- Baseline verification on an unmodified copy: `python -m unittest discover -s tests -q` → 108 tests pass.
- Functional baseline: local Gemini-configurable conversation, research studio, opportunity review, template-built apps, local skills and caching.
- External service status: no new real Gemini/provider request performed in this iteration.

## Alignment contract
Mission: a low-cost, transparent cross-industry research → evaluate → approve → build system operated from one local chat/studio interface.
1. Explicit, user-triggered research only; no surprise network calls or provider tokens.
2. Start with local knowledge and labeled dated snapshot; public source options opt-in.
3. Return source links, provenance, limitations and visible errors; no fabricated verification.
4. Make findings promotable to *unapproved* opportunities; never automatically build, approve, execute code, post online or charge money.
5. Preserve chat-provider isolation; research data is never sent to Gemini without a separate opt-in.
6. Allow source and result verification and preserve reproducible tests and a versioned checkpoint.
7. Keep Python 3.11+, standard-library-only core, loopback-only single-user server and explicit limits.

## Remaining gates after research integration
- Live provider smoke tests on an authorized connected machine (GitHub/arXiv/Gemini).
- Evidence quality and independent research-source validation beyond search metadata.
- Human approval → builder action from chat, currently still via Studio.
- Authentication/TLS/deployment for public use (do not expose local development server).
- Usage metrics from real provider responses, ongoing monitoring and user acceptance.
