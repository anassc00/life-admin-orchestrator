# Native push validation

The application code and Expo config are prepared for Expo push tokens. The remaining check requires the owner's EAS project and a development build; it cannot be completed from the repository alone.

## One-time project setup

From `frontend/`, authenticate with the Expo account that owns the app and link the project:

```bash
npx eas-cli@latest login
npx eas-cli@latest init
```

Keep the generated EAS project identifier in the Expo configuration (`extra.eas.projectId`) or expose it through the app's config before building. Do not commit access tokens or account credentials.

## Development build

```bash
pnpm install --frozen-lockfile
npx eas-cli@latest build --profile development --platform ios
npx eas-cli@latest build --profile development --platform android
```

Install the resulting development build on a physical device. Expo Go is not sufficient for remote push validation on current Android SDKs.

## Acceptance checks

1. Deny notification permission and confirm the app remains usable without registering a token.
2. Grant permission and confirm the backend receives a token through `POST /api/v1/notifications/push-token`.
3. Disable notifications or sign out and confirm the token is deactivated through the corresponding endpoint.
4. Trigger the month-end VES bank-fee review task and confirm the device receives the push notification.
5. Confirm the in-app notification remains available if the device is offline or Expo delivery fails.

Record the EAS project identifier, build identifiers, device platform, and each result in `docs/finance-validation-runbook.md` before marking the restructuring complete.
