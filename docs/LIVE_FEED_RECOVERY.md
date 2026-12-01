# Live feeds: root-cause evidence and recovery

## Observed on 2026-11-30

- Direct Python `urllib.request.urlopen` to GitHub API, Firebase Hacker News, arXiv RSS and YouTube feed returned `URLError` with temporary DNS name-resolution failure. This is an execution environment network restriction, not evidence of a defective parser or permanent upstream outage.
- `python -m frontier_forge doctor` reports `dns-failure` for GitHub, Hacker News and arXiv in the current container. `scan --repos 1 --hn 1 --arxiv 1 --strict` exits **4** with zero imported signals and all three source warnings.
- The connected GitHub tool fetched current `releases/latest` records from LangGraph, ROS 2, PyPSA, Scanpy, NVDA, Playwright and GrapesJS. A previous biotech watchlist entry (Biopython) returned GitHub API 404 because it had no latest published release; V3 uses Scanpy for that sector.
- The seven release links, names, tags and published dates were transcribed from those live tool responses to `snapshots/github-releases-connected-2026-11-30.json`. Release summaries in that snapshot are condensed editorial paraphrases, **not** verbatim complete API payloads.
- `import-snapshot` imported all seven to SQLite in this container, then an explicitly approved LangGraph release lead generated three functioning browser apps and passed artifact QA.

## Reproduce without a paid API

```sh
python -m frontier_forge doctor
python -m frontier_forge doctor --http
python -m frontier_forge --db data/forge.db scan --repos 7 --hn 8 --arxiv 2 --strict
# If direct DNS is unavailable, import the included dated GitHub bridge snapshot:
python -m frontier_forge --db data/forge.db import-snapshot snapshots/github-releases-connected-2026-11-30.json
python -m frontier_forge --db data/forge.db list
```

The snapshot is **dated** and does not refresh itself. A matching connected GitHub source must be queried again and the JSON snapshot recreated for new releases. JSON's `capture_method` field and SHA-256 are not an authentication signature; do not trust files supplied by strangers. The repository allowlist limits the blast radius of forged records. GitHub `releases/latest` is only the latest *non-prerelease published release* and does not represent all emerging code or scientific progress.

For autonomous direct feeds on an internet-connected computer or hosted runner, use the same `scan` command. Optional `.github/workflows/live-smoke.yml` schedules and records an actual public-feed smoke check **after publication to GitHub**. It has not yet run on a remote runner. Partial feeds, source outages, HTTP quotas, the absence of newly published items, and GitHub Actions limits are expected operational cases. Interpret each separately.

## What V3 does not yet do

- Continuous unattended connector-to-database transfer inside ChatGPT.
- Real-time alerts from all sources, independent verification of source claims, competitor surveys or general product invention.
- Execute AI-authored programs, publish social media posts, deploy public sites, use a real Gemini key, or verify market revenue.
- Authenticate public users or host the dashboard on the open web. The local server must remain bound to `127.0.0.1`.
