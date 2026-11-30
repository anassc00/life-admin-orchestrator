# Deployment and improvement record — Render.com + mobile

## Bloque de acceso y cuentas — 2026-11-29

Usuario autorizó un commit limitado. Alcance, comprobaciones y dependencias que
quedan pendientes: [bloque aprobado](docs/approved-access-accounts.md).
Siguiente validación manual: ingresos, gastos e intercambios, comenzando por un
ingreso de sueldo de 100 USD en una cuenta USD vacía.


## Estabilización y aceptación por bloques — 2026-11-28

- [x] Icono propio de Life Admin configurado para Expo, iOS, Android y web;
  detalles en [Diseño del icono](docs/app-icon.md).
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


This document reflects the current repository state. It is an operational record, not
a list of changes that still need to be repeated.

## UI and registration update — 2026-11-28

- Pinker Cherry Cola `#681D3D` anchors the UI; Apple Green `#8DB600` is the
  contrasting action color across Expo and web, including standalone auth pages.
- Shared `brand` and `onPrimary` tokens keep backgrounds and button text readable.
  The tested button foreground/background combinations exceed 4.5:1 contrast.
- Registration asks for alias, email, and password. Self-registration on mobile
  returns a bearer token, persists it, and opens the authenticated app directly;
  web self-registration creates a rotated session and opens the dashboard.
- Alias uses existing name storage without a migration. Public registration creates
  an independent session per user; only the first user in an empty installation is
  given the bootstrap admin role.
- The app header includes a Life Admin wallet icon and a rotating BCV/Binance rate
  ticker beside notifications.
- Validation: 247 tests pass, TypeScript and Ruff lint pass, Django checks pass,
  and the updated Android bundle and backend health endpoint both return HTTP 200.
  Physical-device acceptance is tracked in `PENDING_TASK.md`.
- Fixed the existing account-list delete-handler syntax error found during web
  validation; all 34 rendered template script blocks now pass JavaScript parsing.

## Current deployment shape

- Django backend: Render Docker web service running Gunicorn.
- Celery: one paid worker with embedded beat; do not run embedded beat in more than one
  worker because scheduled tasks would be duplicated.
- PostgreSQL: Render managed database configured by `render.yaml`.
- Redis-compatible broker: Render Key Value/Valkey configured by `render.yaml`.
- Mobile app: Expo/EAS build using `EXPO_PUBLIC_API_URL`.

## Implemented deployment requirements

The following items are already present and should not be reimplemented:

| Area | Current implementation |
|---|---|
| Static files | `whitenoise` dependency, middleware, `STATIC_ROOT`, and production `STORAGES` |
| Health check | `adapters/api/health.py` registered at `/health/` |
| Infrastructure as code | `render.yaml` provisions web, worker, database, and Key Value |
| Container startup | `Dockerfile` uses `uv sync --frozen`, collects static files, and runs `scripts/start.sh` |
| Startup migrations | `scripts/start.sh` applies migrations before Gunicorn starts |
| Secret exclusion | `.dockerignore` excludes `.env`, VCS data, caches, dumps, tests, and local tooling |
| Proxy security | `SECURE_PROXY_SSL_HEADER` and production HTTPS settings are configured |
| CORS | `CORS_ALLOWED_ORIGINS` is environment-driven; development explicitly allows local Expo origins |
| Mobile URLs | EAS preview/production profiles and `frontend/.env.production` use the Render HTTPS URL |
| Local development | `scripts/dev.sh` starts the backend on `0.0.0.0:8001` and documents the mobile port |

## Verification before the first deployment

Run these checks from the repository root:

```bash
uv sync --extra dev
uv run python manage.py check --deploy --settings=config.settings.production
uv run python manage.py collectstatic --noinput --settings=config.settings.production
docker build -t life-admin-orchestrator .
```

Start local dependencies and verify the endpoint used by Render:

```bash
# SQLite is the default local database. Redis is only needed for Celery.
docker compose up redis -d
scripts/dev.sh --backend-only
curl -i http://127.0.0.1:8001/health/
```

The health endpoint is intentionally a liveness check. A successful `/health/` response
does not prove that PostgreSQL, Redis, migrations, or Celery are healthy.

## Operational risks still requiring a decision

### 1. Coordinate migrations before workers consume tasks

`scripts/start.sh` runs migrations in the web container, while the Render worker uses
its own `dockerCommand` and can start independently. A worker may therefore begin
consuming tasks before the web container has completed a migration. Before scaling or
deploying schema changes, choose one migration owner: a Render pre-deploy command, a
one-off release job, or an explicitly ordered deployment step. Do not make multiple
workers run migrations concurrently.

### 2. Make the health check dependency-aware if required

`/health/` currently returns a static liveness response. If Render must remove instances
that cannot reach the database or broker, add separate readiness checks with bounded
timeouts and avoid exposing connection details in the response.

### 3. Keep development IP configuration current

The local backend uses port `8001` and the app fallback currently points at
`http://192.168.0.199:8001`. Update that address when the development machine or network
changes, or replace the fixed fallback with a development-time environment value. Never
use the LAN fallback in preview or production builds.

### 4. Confirm Render plan and retention choices

Render plan availability, pricing, database retention, and Key Value persistence can
change. Verify the current plan before provisioning. Treat free database storage as
disposable unless backups and an upgrade path are configured.

### 5. Configure observability before exposing the service

Consider Sentry or an equivalent error tracker for uncaught web and Celery failures.
Ensure request logs and task logs do not include bearer tokens, passwords, API keys, or
financial payloads.

## Optional improvements

- Agregar filtros a la sección de Movimientos para consultar por fecha, tipo,
  cuenta, categoría y moneda.
- Evaluar un diferenciador visual y funcional para las deudas dentro de los
  presupuestos, sin mezclarlas con los gastos ordinarios hasta definir el
  comportamiento esperado.

- Corregir y reactivar la exportación PDF de Informes. El botón queda oculto por
  decisión de la usuaria (29 de noviembre de 2026), ya que la exportación falla.
  Validar autenticación, manejo de errores HTTP y apertura/guardado del archivo en
  dispositivos móviles y web. El PDF debe respetar el período y la moneda del
  informe consultado, con detalle diario y totales al final, antes de volver a
  mostrar el botón.
- Agregar una pantalla de detalle por meta de ahorro con su historial de aportes,
  retiros, fechas y equivalentes en USD. Por ahora se utiliza el historial general
  de Movimientos.
- Add dependency-aware readiness checks for PostgreSQL and the broker.
- Add a deployment smoke test that checks `/health/`, `/api/v1/docs`, authentication,
  and one authorized finance request against a staging environment.
- Add a single-worker Celery smoke test and verify beat does not schedule duplicate jobs.
- Add Sentry with environment-specific DSNs stored in the hosting provider's secret store.
- Use managed cron jobs instead of embedded beat if scheduled work remains simple and
  does not require Celery task orchestration.

## Mobile production checklist

```bash
cd frontend
eas build --profile preview --platform android
eas build --profile production --platform android
eas build --profile production --platform ios
```

Before each build, verify that the profile's `EXPO_PUBLIC_API_URL` is HTTPS and points
to the intended backend. Local HTTP is only for development devices on the same network.

## Manual deployment steps

1. Review and apply any migration strategy chosen above.
2. Configure `ANTHROPIC_API_KEY` and other secrets in Render; do not commit them.
3. Provision the Blueprint from `render.yaml`.
4. Run the smoke checks after deployment.
5. Create the Django superuser through the Render shell if administrative access is needed.
6. Configure periodic tasks in Django admin and verify one scheduled task end to end.
