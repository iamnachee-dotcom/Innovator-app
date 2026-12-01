# Chat Research-to-Build Workflow: V10 Acceptance and Handoff

## Local chain
1. Launch with `python launch.py` and open `/chat`.
2. Load the dated sample **real release metadata**, or search permitted live GitHub/arXiv sources (when public DNS works). The dated source sample is not a live feed.
3. Select a finding and click **Review for local build**. The action must show the finding, limitations, and an expiring token.
4. Click **Approve this local experiment**. This is consent to an *offline local experiment*, not public deployment.
5. Separately click **Build verified local prototype**. Verify QA result and use the distinct **Product ZIP** and **Python source ZIP** links.
6. Check the full project artifact using the export verifier before trusting its contents. No cloud deploy or account action occurs.

Source inspection applies only to canonical, freshly searched GitHub repository results. It inspects publisher-controlled metadata and an optional README, **not** original research claims, market demand, license obligations of every file, or authenticity of authors.

## Trust and quotas
All research input, code returned from sources, readme excerpts and Gemini output must be treated as untrusted data. No model-generated code executes on the host. Source inspection fetches at most metadata and one README, and may fail if direct DNS is unavailable. The offline build uses zero model calls. Chat approval is session-bound, time-limited and distinct from build. Do not expose the local server publicly.

## How to verify this checkpoint
```
python -m unittest discover -s tests -q
python -m unittest tests.test_v10_chat_http -v
python tools/chat_action_browser_smoke.py
python tools/studio_smoke.py
```
Browser test requires external dev-only Chromium/Playwright. GitHub API and Gemini are optional and live providers are not tested by these offline checks.

## Remaining milestones before a production-ready product
- Real Gemini two-turn chat and API error handling on the *target device*.
- Real live GitHub/arXiv lookups and citations on the target network; backoff, quota handling and service health.
- Chat-bound research inspection with independent corroboration beyond source metadata.
- Model-driven planning and code generation with actual isolation, repeatable tests, and human approval before side effects.
- One authoritative GitHub repository with hosted CI, tagged releases and documented build outputs.
- Authentication, safe secret storage, encrypted transport, resource limits, observability and backups before public hosting.
- End-user acceptance: one user completes chat→research→approve→build→export without engineering assistance.

## Public repository handoff
A repository creation action is not available in the connected GitHub toolset. The user may create an empty **public** `frontier-forge-studio` repository at https://github.com/new. Then extract the ZIP, verify contents and run the tests before using the included `publish_github.sh` script on an authenticated machine. The publish script is optional and **has not been executed**. Do not commit secrets or private databases.

## Definition of done
A *local prototype* is done when the offline actions, tests and UI smoke pass. A *finished customer-facing app* additionally needs real credentials/providers tested on the device, secure deployment, actual workflows, and user validation. Passing unit tests or issuing release numbers does not satisfy that second definition.
