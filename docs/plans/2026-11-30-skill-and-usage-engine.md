# V6 Skills and Connection-Budget Implementation Plan

Goal: preserve V5's approved end-to-end workflows while adding optional ADHD-friendly work organization, Agent Skills routing, and less wasteful public-source/model usage.

1. Baseline: retain and rerun 77 existing tests; cover lazy skills with failing tests before implementation.
2. Skills: write original short SKILL.md instruction files; metadata-only routing; bounded body loading; no code imports, downloading or new permissions.
3. Focus: optional dashboard action-first view and CLI small-step plan; no health inference.
4. Network: allowlist public URLs; time-bounded, SHA-256-verified local cache; no credentials, stale fallback or hidden paid API use.
5. Model: explicit --ai only, bounded safe input with compact source metadata; conservative default output cap; approximate size previews without an LLM request.
6. Verify: full tests, local studio HTTP smoke, actual V6 approve/build/integrity gate, clean source extraction and install; preserve provenance of what could not be tested live.

No claims of autonomous general-purpose coding or exact token/billing savings without provider measurements.
