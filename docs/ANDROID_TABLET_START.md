# Innovator App for Samsung Android tablets

This is a **native Android app** built alongside the existing Python Frontier Forge Studio. It does not require Termux or a computer to run after you have an APK.

## Install the APK from GitHub Actions

1. Open the `Android APK` workflow at https://github.com/iamnachee-dotcom/Innovator-app/actions/workflows/android-apk.yml.
2. Open the newest **successful** run and locate **Artifacts → Innovator-App-Android-APK**.
3. Download the artifact ZIP to your tablet and extract it with the Samsung My Files app. Inside is `android-debug.apk`.
4. Tap the APK. Android may ask you to allow installation from your browser or Files app. Only approve if you trust the repository and downloaded artifact.
5. Launch **Innovator App** from your apps list. Open **Settings**, paste your Gemini API key, and select **Save settings & open chat**. The app can list your available models when you select that button. Connection tests use one explicit request.
6. Use **Chat**, **Research**, **Build**, and **Add-ons** from the top navigation. You can also enable optional focus-friendly instructions.

**Important:** This is a GitHub Actions debug-signed APK for personal testing, not a Play Store release. If you reinstall a later APK signed with a different debug key, Android may require uninstalling the old one, which deletes app-local chat and encrypted key data. A stable release signing key and Android update distribution are future work.

## What the app supports

- Native Android interface, no Termux/Python server.
- Gemini chat with local conversation history and encrypted AndroidKeyStore API-key storage.
- Bounded, opt-in public GitHub and arXiv research (15-minute in-memory cache).
- Offline HTML records-prototype generator (save an HTML file on your tablet).
- Six built-in instruction skills and optional importable JSON instruction packs; imported packs do **not** execute code.
- Link to GitHub Actions for manually downloading a newer APK.

## Honest limitations

The original full Python/Docker Invention Lab **is not available inside this APK**. The Android prototype builder creates safe offline HTML app prototypes, not arbitrary Android code or Docker containers. Direct Gemini calls require network access and a key with appropriate access/quotas. API data sent to Google is governed by Google's terms. The app is single-user; conversations are stored locally, and are not backed up automatically. GitHub Actions builds can compile and test this app, but an emulator/device test is still needed before compatibility is confirmed on a particular Samsung tablet.

## Importing a safe add-on

Create a UTF-8 JSON file with a unique ID (lowercase letters, numbers and hyphens) and short instruction:

```json
{"id":"my-workflow","name":"My workflow","description":"One small workflow","instruction":"Give numbered steps, identify uncertainties, and finish with one next action."}
```

Use Add-ons → Import. Inspect before enabling. This is not an Android plugin or executable module. Future versions can add new native modules through regular versioned APK builds and reviews.
