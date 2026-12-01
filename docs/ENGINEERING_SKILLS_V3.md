# Engineering skills followed for V3

Directly read from GitHub `obra/superpowers`, rather than importing their code into the project:

- `skills/test-driven-development/SKILL.md` — added failing module tests, then implemented bridge/health/site; wrote a concurrent-fetch test that failed under the serial adapter, then changed the implementation.
- `skills/systematic-debugging/SKILL.md` — reproduced DNS failure in isolation, distinguished it from an HTTP/parser error, addressed the source transport boundary, and investigated the browser harness numeric input issue separately.
- `skills/writing-plans/SKILL.md` — scoped changes to a testable V3 plan in `docs/plans/2026-11-30-live-resilience-and-product-factory.md`.
- `skills/verification-before-completion/SKILL.md` — run complete test/compile/clean-package/browser workflow and report remaining unverified cloud connections rather than claiming them.

These are engineering procedures; they provide no special permissions, compute, guaranteed safety or self-optimizing ability.
