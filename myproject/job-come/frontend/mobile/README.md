# JobCome Mobile

Expo + React Native app for Android and iOS. The native slice covers cookie-based sign-in and
session restoration, resume upload and profile switching, profile editing with server-side
version-conflict detection, resume preview, application status updates, text-based mock
interview practice, interview reports, a persisted zh/en UI, opt-in push registration (when an
EAS project is configured), settings, privacy/terms pages and self-service account deletion.

## Local development

```bash
cp .env.example .env
# Set EXPO_PUBLIC_API_BASE_URL to a reachable JC API ending in /api/v1
npm install
npx expo start
```

For a physical phone, `localhost` points to the phone itself; use a development server address reachable on the same network. Set `EXPO_PUBLIC_API_BASE_URL` separately in the EAS `development`, `preview`, and `production` environments; each build profile selects its matching environment, so API hostnames stay out of `eas.json`.

## Security and upload behavior

- `jc_session` and `jc_guest` cookie values are stored only in `expo-secure-store`; no bearer token is introduced.
- Active mock-session identifiers and question progress are stored in SecureStore for recovery; unsent answer drafts remain in memory only.
- Login credentials and resume contents are not written to logs.
- Resume files use the existing `POST /profiles/upload` multipart endpoint; the server enforces the 15 MB limit and starts background parsing.
- Accepted extensions: PDF, DOC, DOCX, TXT, JPG/JPEG, PNG and WebP.

## Languages

The UI ships Simplified Chinese and English. The first launch follows the device language and
the explicit choice is persisted in SecureStore (`jc.ui.locale`). UI language and content
language stay independent: an English UI does not open English mock interviews, and resume or
reply language remains a per-profile/per-session setting.

## Native builds

`eas.json` defines three profiles: `development` (installs `expo-dev-client` and uses the
`development` channel), `preview` (internal distribution) and `production` (auto-incremented
version code). Each profile reads `EXPO_PUBLIC_API_BASE_URL` from its matching EAS
environment, so create it once per environment:

```bash
eas env:create --environment preview --name EXPO_PUBLIC_API_BASE_URL \
  --value https://jc.sspacee.com/api/v1 --visibility plaintext
```

Then, after `eas init` (which writes `extra.eas.projectId` into `app.json`):

```bash
eas build --platform android --profile development   # dev client for device iteration
eas build --platform android --profile preview
eas build --platform all --profile production
```

Push registration needs that EAS project id. Without it the settings screen reports
notifications as unavailable instead of silently failing, and no token is registered. Store
submission still requires Apple/Google developer accounts, signing credentials, privacy
declarations and review assets; a build is not a store release.

### Local Android build

A release APK can also be produced on a machine with the Android SDK and JDK 17+ without EAS.
Expo generates `android/` from `app.json` (CNG); the directory is gitignored and never edited
by hand.

```bash
# frontend/mobile
echo 'EXPO_PUBLIC_API_BASE_URL=https://jc.sspacee.com/api/v1' > .env.local
npx expo prebuild --platform android --no-install
cd android
printf 'sdk.dir=%s\n' "$HOME/Library/Android/sdk" > local.properties
./gradlew :app:assembleRelease -PreactNativeArchitectures=arm64-v8a
# app/build/outputs/apk/release/app-release.apk
```

The release build is signed with the debug keystore until a real signing config is added, so it
is for sideloading and internal verification only. Re-run `npx expo prebuild --clean` after
changing `app.json` plugins.
