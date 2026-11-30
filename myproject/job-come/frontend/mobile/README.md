# JobCome Mobile

Expo + React Native app for Android and iOS. The current native slice covers cookie-based sign-in/session restoration, resume upload and profile switching, application status updates, text-based mock interview practice, and interview reports. App review, push notifications, editing and resume preview still need follow-up work.

## Local development

```bash
cp .env.example .env
# Set EXPO_PUBLIC_API_BASE_URL to a reachable JC API ending in /api/v1
npm install
npx expo start
```

For a physical phone, `localhost` points to the phone itself; use a development server address reachable on the same network. Set `EXPO_PUBLIC_API_BASE_URL` separately in the EAS `development`, `preview`, and `production` environments. Each build profile selects its matching environment; do not put API hostnames in `eas.json`.

## Security and upload behavior

- `jc_session` and `jc_guest` cookie values are stored only in `expo-secure-store`; no bearer token is introduced.
- Active mock-session identifiers and question progress are stored in SecureStore for recovery; unsent answer drafts remain in memory only.
- Login credentials and resume contents are not written to logs.
- Resume files use the existing `POST /profiles/upload` multipart endpoint; the server enforces the 15 MB limit and starts background parsing.
- Accepted extensions: PDF, DOC, DOCX, TXT, JPG/JPEG, PNG and WebP.

## Native builds

Use EAS development/preview builds for device validation. Store builds still require Apple/Google developer accounts, signing credentials, privacy declarations and review assets. No store package is produced by this source change.
