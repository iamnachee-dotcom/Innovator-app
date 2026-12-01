# Frontier Forge V6 — local verification, 2026-11-30

## Inspected baseline and sources
- Based on existing `/mnt/data/frontier-forge-v5` source, preserving V1–V5 modules.
- Baseline V5 reported 77 tests; V6 regression command verifies 91 current tests.
- Reviewed `anthropics/skills`, `obra/superpowers`, `ayghri/i-have-adhd`, and `ravila4/claude-adhd-skills` on GitHub via connected read-only repository actions. None of their scripts were copied, installed, or executed.

## Verified locally
- `python -m unittest discover -s tests -q`: **91 tests passed**, including public-cache expiry, corruption, denylist, metadata-only skill discovery, opt-in focus, and zero-execution checks.
- `python tools/studio_smoke.py`: **HTTP PASS**, create, approve, evidence, trial, schema, run, 3 browser artifacts, 2 verified ZIP exports; **38 QA checks**.
- `python -m compileall -q frontier_forge`: syntax checked.
- CLI commands: `skills`, `skill-route --focus`, `skill-context --max-chars`, `focus-plan --focus`, `prompt-budget`, `usage`: locally inspected, no remote calls.
- Browser: system Chromium 144 with Playwright via `/usr/bin/chromium`, `set_content(dashboard(...))`: optional focus button toggles and `aria-pressed` state updates, no page errors. It did not exercise a remote deployment.
- Public adapter unit test: two identical API fetches cause one mocked network call while cache entry is valid, two calls after expiry, and failed/garbled cache data causes refetch. This **does not prove live external network savings**.

## Security and accuracy boundaries
- Skills are first-party plain-text instructions with a static name allowlist; no execution, auto-install, new external permissions or implicit ADHD/health inference.
- In a representative local request, V5 used **1,003 prompt characters** versus V6 **976** (about 2.7% fewer); these are characters, not provider tokens. The requested maximum output is **450** versus **850** (47% lower cap), which is not evidence of real-world token usage.
- JSON/XML is validated before cache write; malformed responses are not cached.
- Input Gemini prompt capped at 2,500 characters; maximum requested output defaults to 450 tokens, configurable but clamped at 128–800. No actual model request or provider billing tokens verified.
- Only public GitHub/HN/arXiv/YouTube endpoints are cached. Cache is not a data verification service and never silently serves stale results when a fresh call is required.
- Live direct DNS, hosted GitHub Actions, real Gemini calls, Docker-host isolation and public cloud deployment remain **unverified or blocked** in this build environment.
