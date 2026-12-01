#!/usr/bin/env bash
# Intentional manual publishing script; never runs unless owner executes it.
set -euo pipefail
cd "$(dirname "$0")"
command -v git >/dev/null || { echo 'git is required'; exit 2; }
command -v gh >/dev/null || { echo 'GitHub CLI (gh) is required'; exit 2; }
python -m unittest discover -s tests -q
python tools/chat_smoke.py
python -m unittest discover -s tests -p test_chat_research_http.py -q
# Optional browser smoke: python tools/settings_browser_smoke.py
# Keep obvious secrets out of the public source. .env is already ignored.
if find . -type f \( -name '.env' -o -name '*.pem' -o -name '*.key' \) ! -path './.git/*' | grep -q .; then
    echo 'Secret-looking files found; inspect/remove before publishing.' >&2
    exit 3
fi
if grep -R -I -E '(^|[^[:alnum:]_])(ghp_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{30,}|AIza[A-Za-z0-9_-]{30,}|sk-[A-Za-z0-9]{30,})' \
    --include='*.py' --include='*.md' --include='*.json' --include='*.yml' --include='*.toml' .; then
    echo 'Possible credential detected. Do not publish.' >&2
    exit 3
fi
if [[ ! -d .git ]]; then git init -b main; fi
git add .
git status --short
read -r -p 'Publish the listed source files to a NEW PUBLIC GitHub repository? Type YES: ' choice
[[ "$choice" == 'YES' ]] || { echo 'Cancelled'; exit 4; }
git commit -m 'feat: Frontier Forge guarded invention lab and research studio' || { echo 'Commit failed or nothing to commit'; exit 5; }
repo="${REPO_NAME:-frontier-forge-studio}"
gh auth status
gh repo create "$repo" --public --source=. --remote=origin --push
echo 'Verify the repository URL and hosted Actions before declaring publication successful.'
