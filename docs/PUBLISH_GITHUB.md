# Public GitHub publication — owner handoff

**Current status: NOT PUBLISHED.** The connected GitHub app can edit accessible repositories but has no repository-creation action. The connected account has no writable owner repositories. Do **not** publish this source to the unrelated private repository that is available through the connection.

## Simplest publication path (one manual prerequisite)

1. On the account that should own this project, visit [GitHub: Create a new repository](https://github.com/new). Name it `frontier-forge-studio`, choose **Public**, and create it **empty** (do not initialize README or license).
2. On the computer holding this extracted source, authenticate GitHub CLI (`gh auth login`) and confirm you own the right account (`gh auth status`). Run `bash publish_github.sh`. The script runs local tests and basic secret checks, asks you to confirm the public upload with `YES`, initializes Git and creates/pushes the repository using GitHub CLI. **If the repository already exists** instead of running the automatic creation script, use the manual commands below.
3. Check the new GitHub repository and **Actions → Python tests**, verify hosted CI is green, and review files for private data. GitHub publication is not equivalent to public production hosting.

If you already created an empty repository, from this source directory:

```sh
python -m unittest discover -s tests -q
git init -b main
git add .
git status --short
git commit -m "feat: Frontier Forge Studio with guarded invention lab"
git remote add origin https://github.com/YOUR_USERNAME/frontier-forge-studio.git
git push -u origin main
```

Check `.gitignore` and `git status --short` carefully before any push. No secrets, `.env`, SQLite databases, output bundles, keys, or backup archives may go to a public repo. Use GitHub's credential manager rather than embedding an API key in a remote URL.

## External acceptance requirements

- Configure Gemini in **Settings** on your target computer and make one real request through this exact installed application; check provider-reported usage.
- Install Docker, pin and verify the test image's digest, complete one actual container test, and manually inspect a generated source archive.
- Run the mobile and desktop interface tests on your intended device.
- Perform threat modeling/security review before exposing this loopback-only application on a public server; multiuser auth and TLS are not part of this build.
- Have a real person test a product against criteria the model did not write. Research novelty, commercial demand and rights independently.
