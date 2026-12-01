# Autonomous Invention Lab: engineering and acceptance

## What is implemented

The existing single-user local Studio handles research, saved leads, source labels, reviews, approval, the Gemini chatbot, app blueprints, and reviewed-template application builds. A new **Invention Lab** at `/invent` connects an approved opportunity (or a fresh user-entered brief) to an opt-in code-generation workflow:

1. The owner enters a name, goal, and 1–8 checkable acceptance criteria and chooses a maximum repair budget of 0–2 attempts.
2. The owner explicitly approves up to 1–3 Gemini code-generation calls. The API key is read from the existing Settings page; it is not entered in the prompt or placed in the URL.
3. A read-only Docker preflight checks for a local image; if unavailable, the worker stops **before any AI call**. `python:3.12-alpine` must already be present on the machine. No automatic pulls.
4. Gemini returns a bounded **JSON mapping of source files**. Only `README.md`, restricted `src/*.py`, and `tests/*.py` locations are accepted. All Python is parsed for syntax, not imported or executed on the host. Generated code is untrusted.
5. The worker writes source to a uniquely named local directory, runs `unittest discover` inside a Docker container with no networking, read-only source mount, read-only root, dropped capabilities, no privilege escalation, a nonroot user, and bounded CPU/memory/PIDs/time. This is **hardening, not a proven security boundary**.
6. When tests fail, the agent can ask Gemini for a **complete replacement** using a bounded error excerpt, up to the owner's configured repair limit. No recursive or indefinite agent spawning.
7. **Only if container tests pass**, the application prepares a source ZIP with SHA-256 integrity manifest and a report. The user must inspect, independently test acceptance, and authorize any deployment. A ZIP manifest is not a digital signature or proof of program safety.

## Explicit limits

- Without Docker or a pre-approved local image, the new worker **cannot run generated code** and does not consume Gemini API quota. The existing template builder still works offline.
- No real Gemini request or Docker container execution could be performed in this build environment. Fake-provider and injected-runner tests verify wiring, request formatting, repair limits and failure cases—not real provider behavior or hardened kernel isolation.
- Generated tests may be wrong or trivial. For stronger checks, a human may provide a trusted `unittest` acceptance file with CLI `--owner-acceptance`. It is copied into the container project and cannot be overwritten by Gemini; this is still not proof of general correctness.
- Source output is intentionally limited to small **Python standard-library applications**. It is not a general Android or multi-language coding agent.
- No automatic self-updating skills, user-account creation, unauthenticated public hosting, social posting, financial transactions, payment or repo publishing.
- Gemini pricing, quotas, model access and request time vary by the owner's API project. Optional feature must be explicitly run by the owner.

## Local setup

From the source directory, Python 3.11+:

```sh
python launch.py
```

Open `http://127.0.0.1:8787/settings` to save the Gemini API key through the GUI, then `http://127.0.0.1:8787/invent` for the Invention Lab. If you already have an approved Studio opportunity, open its **Invention Lab — generate code** link to prefill the brief.

For code execution, install Docker from the official vendor and **manually** prepare the allowed image:

```sh
docker pull python:3.12-alpine
python -m frontier_forge invent-readiness
```

This pull downloads a third-party container image; review its provenance and digest before relying on it. It requires internet at setup, but the Docker test runs with `--network=none` and `--pull=never`. The current application does not verify a pinned image digest, so production hardening is still required.

Optional CLI example (`docs/invention-example.json`):

```sh
python -m frontier_forge --output output invent docs/invention-example.json --confirm-api --max-repairs 1
python -m frontier_forge verify-invention path/to/invention-...-sandbox-tested.zip
```

The optional CLI `--owner-acceptance tests/test_owner_acceptance.py` injects a test file that the AI is barred from replacing. These tests execute in the same restricted container, **never directly on the host**.

## Validation commands

```sh
python -m unittest discover -s tests -q
python tools/studio_smoke.py
python tools/chat_smoke.py
python tools/invention_browser_smoke.py  # optional Playwright + local Chromium
```

A pass proves the tested local behaviors. It does *not* prove a live paid-free Gemini model will follow the output schema, that a user problem is truly solved, or that Docker defeats every malicious payload.

## Publishing and maintenance

The public repository should be named `frontier-forge-studio`, contain source and tests only, and retain this limitation statement. **No database, saved Gemini key, local history, or output folder may be committed.** For GitHub creation, see `docs/PUBLISH_GITHUB.md`. Hosted CI can run the standard offline suite without credentials; the optional Docker smoke workflow only runs when explicitly dispatched.
