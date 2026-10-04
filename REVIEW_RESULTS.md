# Strict Review Results

## Scope

The review covered `IMPROVEMENTS.md`, `PENDING_TASK.md`, the mobile API URL
configuration, and the deployment files referenced by those documents.

Review posture: adversarial production review. Findings were limited to behavior,
security, resilience, maintainability, and real operational failure modes.

## Findings and resolution

### 1. Development API port mismatch — important

`scripts/dev.sh` and the diagnostic used port `8001`, while
`frontend/constants/config.ts` fell back to port `8081`. Without an explicit
`EXPO_PUBLIC_API_URL`, the mobile app could send API requests to Expo/Metro instead of
Django.

Resolution: the fallback now uses port `8001`, matching the backend launcher and the
development diagnostic.

### 2. Deployment guide contradicted the repository — important

`IMPROVEMENTS.md` stated that deployment fixes had already been applied and then listed
the same files and settings as missing. This could cause duplicated changes or an
incorrect deployment decision.

Resolution: `IMPROVEMENTS.md` was rewritten as a current-state record with implemented
requirements, verification commands, operational risks, and real remaining decisions.

### 3. Android remediation did not match the Expo project — important

`PENDING_TASK.md` instructed the operator to edit native Android files even though the
repository does not track `frontend/android/` and uses Expo app configuration and EAS
profiles. Those edits would not reliably affect the build.

Resolution: the diagnostic now checks Expo configuration first, limits cleartext HTTP to
development, and treats native manifest edits as applicable only after a tracked native
project exists.

### 4. Local settings path was incorrect — minor

The diagnostic referenced `config/settings/local.py`, which does not exist. The active
local settings are in `config/settings/development.py`.

Resolution: the diagnostic now points to `development.py` and explains how to verify the
active settings module.

## Remaining work

The review did not apply infrastructure changes for migration ownership, dependency-aware
readiness checks, observability, or hosting plan selection. These are operational choices
documented in `IMPROVEMENTS.md` and require deliberate deployment decisions.

Local development now uses SQLite by default. PostgreSQL remains the deployment database
and can still be enabled locally by setting `USE_SQLITE=false` and configuring its
connection variables.

## Validation

- Confirmed the backend development port in `scripts/dev.sh` is `8001`.
- Confirmed the mobile fallback now uses `8001`.
- Confirmed `/health/` is registered at the project root.
- Confirmed no tracked `frontend/android/` directory exists.
- Confirmed the updated documents reference existing settings and deployment files.
