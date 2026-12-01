#!/usr/bin/env bash
# Publish the tested Frontier Forge source to the ALREADY CREATED repo.
set -euo pipefail
cd "$(dirname "$0")"
repo='https://github.com/iamnachee-dotcom/Innovator-app.git'
command -v git >/dev/null || { echo 'Install Git first: https://git-scm.com/downloads' >&2; exit 2; }
command -v python >/dev/null || { echo 'Install Python 3.11+ first.' >&2; exit 2; }
echo 'Running offline regression tests before any public upload...'
python -m unittest discover -s tests -q
python tools/chat_smoke.py
# Keep credentials and local state out of public source.
if find . -type f \( -name '.env' -o -name '*.pem' -o -name '*.key' -o -name '.gemini-local.json' \) ! -path './.git/*' | grep -q .; then
  echo 'Potential private credentials detected. Remove them before uploading.' >&2
  exit 3
fi
if [[ ! -d .git ]]; then git init -b main; fi
if git remote get-url origin >/dev/null 2>&1; then
  current="$(git remote get-url origin)"
  if [[ "$current" != "$repo" && "$current" != 'git@github.com:iamnachee-dotcom/Innovator-app.git' ]]; then
    echo "Wrong origin remote: $current" >&2; exit 4
  fi
else
  git remote add origin "$repo"
fi
git add -A
git status --short
printf '\nThis will publish the listed source files to %s. Type PUBLISH to continue: ' "$repo"
read -r reply
[[ "$reply" == PUBLISH ]] || { echo 'Cancelled'; exit 5; }
if ! git diff --cached --quiet; then git commit -m 'feat: publish Frontier Forge Studio guarded invention lab'; fi
git push --set-upstream origin main
printf '\nGitHub push completed. Check https://github.com/iamnachee-dotcom/Innovator-app/actions for CI results.\n'
