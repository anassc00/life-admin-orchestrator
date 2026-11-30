# Deep diagnostic: mobile app cannot reach the backend

## Bloque de acceso y cuentas — 2026-11-29

Usuario autorizó un commit limitado. Alcance, comprobaciones y dependencias que
quedan pendientes: [bloque aprobado](docs/approved-access-accounts.md).
Siguiente validación manual: ingresos, gastos e intercambios, comenzando por un
ingreso de sueldo de 100 USD en una cuenta USD vacía.


## Estabilización y aceptación por bloques — 2026-11-28

- [ ] Aceptar visualmente el nuevo icono en el encabezado de Expo y en una nueva
  compilación instalada de Life Admin (iOS/Android).
- [x] Ojo de contraseña, textos visibles en español y etiquetas de enumeraciones.
- [x] Registro sin cuentas, categorías ni metas precargadas; limpieza local con
  respaldo. Conservar el usuario actual: no repetir el restablecimiento.
- [x] Una moneda por cuenta en Expo/web y validación API; saldo mostrado en esa moneda.
- [x] Iconos de navegación, campana, bandeja y marcado de notificaciones con control
  de pertenencia al usuario.
- [x] Actualización al volver a las listas y después de guardar en los formularios.
- [x] Presupuestos visibles por mes, meses con nombre, primera/segunda quincena y
  creación con un solo monto disponible. Totales coherentes con gastos sin partidas.
- [x] Tasas BCV dólar/euro y Binance compra/venta consultadas y guardadas correctamente.
- [x] 254 pruebas aprobadas, TypeScript, Ruff y comprobaciones de JavaScript/Metro.
- [ ] Prueba del usuario por bloques, empezando por acceso y cuentas.
- [ ] Recepción push en una compilación nativa configurada (la bandeja sí se puede
  probar en Expo Go).
- [ ] Revisión y commits de los bloques aceptados; todavía no se hizo commit ni push.
- [ ] Deuda global: 615 errores mypy en 68 archivos y 31 archivos fuera de formato.

El detalle, la auditoría de español y el orden de aceptación están en
[Estabilización de la interfaz](docs/ui-stabilization.md).
Esta entrada prevalece sobre los estados históricos siguientes.


## UI and registration acceptance — 2026-11-28

- [x] Replace the old Metro runtime with an Expo SDK 57-compatible dependency.
- [x] Use Apple Green for action contrast and pinker Cherry Cola for the UI base.
- [x] Replace first/last-name inputs with a validated alias in web and Expo registration.
- [x] Persist the mobile registration token and activate auth without a separate login.
- [x] Verify cookie-free bearer access, web session rotation, invalid aliases,
  and rollback if token creation fails.
- [x] Allow public registration for each user with isolated sessions and user data.
- [x] Add a rotating BCV and Binance reference-rate ticker beside notifications.
- [x] Run 247 tests, TypeScript, Ruff lint, Django checks, and Android bundle checks.
- [ ] Confirm the new palette on the owner's phone after Reload in Expo Go.
- [ ] Confirm register → dashboard → close/reopen → still signed in on a device.
  Use an isolated test database when checking self-registration on a shared or
  deployed environment. Local accounts and financial data must be preserved.
- [ ] Confirm a second person can register without an admin session and verify the
  animated rates ticker on device.
- [ ] Resolve repository-wide typing and formatting debt separately: mypy reports
  644 errors in 70 files; the format check reports 35 files outside this change's
  edited Python scope. Edited Python files pass formatting checks.

See `docs/finance-restructuring-progress.md` for the continuing implementation record.

## Context

The Expo/React Native app in `frontend/` starts but may fail to communicate with the
Django backend. This checklist diagnoses the complete path from the effective Expo URL
to the backend response. It is written for the current repository layout.

## Diagnostic steps

### 1. Effective URL and environment

- Read the root `.env`, `frontend/.env*`, `frontend/constants/config.ts`, and
  `frontend/eas.json`.
- Confirm that `EXPO_PUBLIC_API_URL` points to the backend, not the Expo/Metro server.
  The local backend launched by `scripts/dev.sh` listens on `0.0.0.0:8001`; the app's
  development fallback must therefore use port `8001`.
- Confirm the LAN address is current before using the fallback. On macOS, inspect
  `ifconfig` and compare the active interface address with the configured URL.
- Confirm every EAS profile has an intentional API URL. Production and preview should
  use HTTPS; local development may use the LAN URL.

### 2. Backend settings and reachability

- Read `config/settings/development.py` (not `config/settings/local.py`) and
  `config/settings/production.py`.
- For local development, verify `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`,
  `DJANGO_SETTINGS_MODULE`, and the selected database configuration.
- Check the database only when the selected settings require it. For PostgreSQL, verify
  the configured `DATABASE_URL` and run `pg_isready`; for `USE_SQLITE=true`, do not
  diagnose a missing PostgreSQL service as the root cause.
- Start the backend with `scripts/dev.sh --backend-only`, or explicitly with
  `uv run python manage.py runserver 0.0.0.0:8001`.
- Test the unauthenticated health endpoint first:
  `curl -i http://<LAN-IP>:8001/health/`.
  Test `/api/v1/auth/me` only with a valid bearer token; a 401 response proves the
  backend is reachable and is not itself a network failure.

### 3. Expo request flow

- Read `frontend/lib/api/client.ts` and verify the URL, JSON headers, and bearer token
  behavior.
- Read `frontend/features/auth/authStore.ts` and verify that no-token bootstrap avoids
  an API call while an invalid token is cleared or reported as unauthenticated.
- Read the login and registration screens and confirm they call the API client paths.
- Check the device/emulator network route, firewall, VPN, and whether the Django server
  is bound to `0.0.0.0` rather than `127.0.0.1`.

### 4. Android and Expo configuration

- This repository uses Expo configuration and does not currently contain a tracked
  `frontend/android/` project. Do not create or edit native Android manifests as a first
  fix.
- For local HTTP builds, inspect `frontend/app.json` or an eventual `app.config.*` and
  use Expo's supported Android cleartext configuration only for development. Keep
  production builds on HTTPS.
- If a native `frontend/android/` directory is later committed, inspect its manifest
  and network security config as part of that separate workflow.

### 5. Token storage and platform behavior

- Confirm `expo-secure-store` is available in native builds and that web uses the
  browser storage branch intentionally.
- Verify that login persists the token, authenticated requests send it, logout removes
  it, and an invalid token does not leave the app stuck in a loading state.

### 6. Runtime evidence

- Inspect Metro logs and the device console for the effective request URL and error type.
- On Android, use `adb logcat` only when an Android device/emulator is available, for
  example: `adb logcat | grep -i "network\|fetch\|http\|cleartext"`.
- Compare the observed status code with the expected layer: DNS/connectivity failure,
  TLS failure, CORS rejection, HTTP 401/403, or an application 5xx are different causes.

## Deliverable

Report:

1. Problems ordered by probability of being the root cause.
2. A concrete fix for each confirmed problem, including exact files.
3. Commands or runtime checks that verify each fix.
