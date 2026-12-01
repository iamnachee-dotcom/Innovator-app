# Frontier Forge V8: single-screen Gemini onboarding and verification

## What changed

- Local `/settings`: paste an existing Gemini API key, select model, save or remove credentials, or run one explicit provider test. No secrets returned over GET.
- Filesystem persistence: owner-only (0600 on POSIX) `data/.gemini-local.json`, omitted from Git; key at rest is plaintext, not encrypted. A session-only memory option avoids disk persistence.
- `GEMINI_API_KEY` environment variables take precedence; UI makes this clear.
- `/chat` becomes the default launch page. Real Gemini mode becomes the default **only after** key configuration. Old scripted-demo messages are not sent to the provider.
- Studio button for one Gemini-powered research analysis per approved pipeline run, using the same settings. CLI build/run `--ai` uses the same config.
- `tools/live_gemini_check.py --yes-live` also reads the saved settings; no API call runs implicitly.

## Test boundaries

Offline regression tests validate authorization, storage, restart, local HTTP, request contract and browser controls; they do **not** establish that the key works at Google, that a free tier is active, or that an answer is correct. Use the optional test button and real conversation on your machine for provider proof. A successful response means the API responded, not that Gemini's factual answer is accurate.

## Local launch

1. Run `start.bat` (Windows) or `./start.sh` (macOS/Linux), or `python launch.py`.
2. In the opened chat, select `Connect Gemini / Settings`.
3. Paste a key and choose model, save, and return to chat.
4. Ask a fresh question in Gemini mode. Local history is saved until you delete the conversation.

## Never publish this local server directly

It has no accounts, HTTPS or public-service auth. The filesystem owner may read the SQLite database and saved credentials. Never commit `data/`, reveal your key to screenshots, or host port 8787 for public traffic.
