# Publish the tested source to the already-created public GitHub repository.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$repo = 'https://github.com/iamnachee-dotcom/Innovator-app.git'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git is required: https://git-scm.com/downloads' }
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python 3.11+ is required.' }
python -m unittest discover -s tests -q
if ($LASTEXITCODE -ne 0) { throw 'Offline tests failed. No publication performed.' }
python tools/chat_smoke.py
if ($LASTEXITCODE -ne 0) { throw 'Chat smoke test failed. No publication performed.' }
$private = Get-ChildItem -Recurse -Force -File | Where-Object { $_.FullName -notmatch '[\\/]\.git[\\/]' -and ($_.Name -eq '.env' -or $_.Name -eq '.gemini-local.json' -or $_.Extension -in @('.pem','.key')) }
if ($private) { throw 'Potential private credentials found. Remove before uploading.' }
if (-not (Test-Path .git)) { git init -b main; if ($LASTEXITCODE -ne 0) { throw 'git init failed.' } }
$origin = git remote get-url origin 2>$null
if ($LASTEXITCODE -eq 0) {
 if ($origin -ne $repo -and $origin -ne 'git@github.com:iamnachee-dotcom/Innovator-app.git') { throw "Unexpected origin remote: $origin" }
} else { git remote add origin $repo; if ($LASTEXITCODE -ne 0) { throw 'Unable to configure Git remote.' } }
git add -A
if ($LASTEXITCODE -ne 0) { throw 'Unable to stage files.' }
git status --short
$confirmation = Read-Host "Publish to $repo? Type PUBLISH"
if ($confirmation -ne 'PUBLISH') { throw 'Cancelled.' }
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -m 'feat: publish Frontier Forge Studio guarded invention lab'; if ($LASTEXITCODE -ne 0) { throw 'git commit failed.' } }
git push -u origin main
if ($LASTEXITCODE -ne 0) { throw 'GitHub push failed. Check GitHub authentication or repository access.' }
Write-Output 'Upload completed. Review repository Actions for test results.'
