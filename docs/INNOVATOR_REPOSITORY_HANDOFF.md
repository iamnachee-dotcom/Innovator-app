# Innovator App — existing GitHub repository publication

**Destination:** https://github.com/iamnachee-dotcom/Innovator-app

**Release source:** Frontier Forge Studio 0.12.0, local-first single-user Python application. Includes chatbot, browser Gemini API setup, source-labeled research, explicit opportunity approval, nine skills, reviewed template product generator, and experimental Docker-gated Python coding agent.

**Current status:** GitHub repository exists and is public but the current ChatGPT GitHub integration returned HTTP 403 `Resource not accessible by integration` when creating a file and when creating a Git blob. No new files or commits have been published through that integration.

**Cause observed:** GitHub tool listed its only GitHub App installation under `stevenaguiar2021-cyber`; the new repository belongs to `iamnachee-dotcom`. The app needs an installation authorized for the repository owner with repository Contents write access.

## Option 1 — restore ChatGPT GitHub write access

In ChatGPT GitHub plugin settings, reconnect/authorize access to the `iamnachee-dotcom` account and ensure the GitHub app installation includes `Innovator-app`, with Contents: Read and write. Retry a small write from ChatGPT. Repository metadata showing `push:true` is not enough; an actual commit must succeed.

## Option 2 — upload locally using Git authentication

1. Extract the release ZIP on a computer with Python 3.11+ and Git. Do not place a real API key in the repository or a script.
2. From the extracted `frontier-forge-studio` folder, run `bash PUBLISH_TO_INNOVATOR_APP.sh` on macOS/Linux/Git Bash or `./PUBLISH_TO_INNOVATOR_APP.ps1` in Windows PowerShell.
3. The scripts rerun tests and a chat smoke check, reject common private credential files, show the files to publish, require the word `PUBLISH`, and push to the existing repository. Git authentication is handled by the local Git credential manager or browser prompt.
4. Visit the [repository Actions tab](https://github.com/iamnachee-dotcom/Innovator-app/actions) and verify `Python tests` passes. Do not interpret a pushed commit as successful CI without seeing a completed green run.

## Product acceptance after publishing

- On target hardware, launch `python launch.py`, enter Gemini key in Settings, test a real two-turn exchange, and verify no secret appears in chat exports.
- Test a real GitHub research feed from a machine with internet; validate sources and caching.
- For experimental code creation, install Docker, pin the test image digest, and only run generated code in the configured isolated sandbox. No Docker means the flow must stop with zero model calls.
- Do not publicly host the local server as-is. It lacks a multiuser authentication/security layer.

**Limits:** This build is not an Android APK, hosted service, proof of real Gemini/Docker agent execution, or independently verified commercially useful invention.
