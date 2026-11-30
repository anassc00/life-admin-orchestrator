# Finance Restructuring Progress

## Último checkpoint — 2026-11-29

- Movimientos: la moneda se obtiene de la cuenta elegida en ingresos, gastos e
  intercambios; destino de intercambio restringido a otra moneda. «Otros» permite
  guardar una nota de ingreso, visible en la lista. Las tasas visibles en la cinta
  y los informes se muestran con un máximo de cuatro decimales, conservando la
  precisión interna. Pendiente aceptación en el dispositivo para este bloque.

Commit `c442d68`: acceso y cuentas, validado con 27 pruebas y TypeScript en una
copia del índice. Sin push. Navegación compartida y reestructuración financiera
pendientes; siguiente prueba manual: ingreso de sueldo de 100 USD.
Detalle: [bloque aprobado](approved-access-accounts.md).

## Estabilización y aceptación por bloques — 2026-11-28

- [x] Crear e integrar icono propio de Life Admin; TypeScript y dimensiones PNG
  comprobados. Pendiente aceptación visual en dispositivo; ver [diseño](app-icon.md).
- [x] Habilitar cuentas de usuario independientes sin aprobación. Solo el primer
  registro de una instalación vacía recibe el rol inicial de administración.
- [x] Añadir icono de Life Admin y cinta giratoria junto a notificaciones para BCV
  USD/VES, BCV EUR/VES y Binance P2P compra/venta USDT/VES.
- [ ] Aceptación en Expo: registrar un segundo usuario sin sesión de administrador y
  confirmar que la cinta muestra y rota las tasas junto a la campana.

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
[Estabilización de la interfaz](ui-stabilization.md).
Esta entrada prevalece sobre los estados históricos siguientes.


**Last updated:** 2026-11-28
**Current phase:** Phase 2 — finance domain foundations and integration

## Latest follow-up — UI palette and registration (2026-11-28)

- [x] Updated the default palette to pinker Cherry Cola `#681D3D` and Apple Green
  `#8DB600` for buttons, links, active navigation, and selected controls. This replaces
  the earlier `#4A0B18` choice documented in the historical entries below.
- [x] Synchronized Expo/CSS themes, removed old purple accents from standalone web
  pages and charts, and added contrasting foreground tokens for green buttons.
- [x] Replaced registration name/surname fields with a trimmed, 1–150 character alias.
- [x] Added atomic mobile registration/token creation and persisted the token before
  activating app auth. Web registration rotates its session and enters the dashboard.
- [x] Preserved existing name storage and the first-user/admin registration policy;
  admin account creation does not replace the administrator's session.
- [x] Updated API documentation and added integration coverage for successful web /
  mobile sessions, validation, permissions, session rotation, and rollback.
- [x] Fixed a pre-existing JavaScript syntax error in the web account list's delete
  handler; account names are escaped as HTML and read from row data instead of being
  interpolated into executable handlers. All 34 rendered web script blocks parse.
- [x] Validation: 247 tests, TypeScript, Ruff lint, Django checks, and Android bundling
  pass. Button contrasts exceed 4.5:1. Both local servers are running.
- [ ] Owner device acceptance: reload Expo, inspect the colors, and exercise new
  registration plus app reopen against an isolated test database.
- [ ] Global quality backlog: 644 mypy errors in 70 files and 35 files requiring
  formatting remain outside this follow-up's focused validation.

Workflows: `new-feature` covered user DTO/use cases, API/token issuance, frontend
auth/theme files and tests; `update-docs` synchronized this ledger, the restructuring
plan, API contract, `IMPROVEMENTS.md`, and `PENDING_TASK.md`. No migration is required
for this follow-up. Phone confirmation is still pending; do not mark it as completed
based on bundle compilation alone.

## Completed

- [x] Documented the target finance restructuring in `docs/finance-restructuring-plan.md`.
- [x] Confirmed VES, USD, and USDT as operational currencies.
- [x] Confirmed original-currency balances plus USD normalization.
- [x] Confirmed explicit error when the latest persisted BCV rate is missing.
- [x] Confirmed parent categories and user-managed subcategories.
- [x] Confirmed monthly and biweekly budgets with manually entered funding allocations.
- [x] Confirmed automatic budget suggestion from expense date and manual override.
- [x] Confirmed computed, atomic exchanges between different accounts and currencies.
- [x] Confirmed BCV/Binance refresh at 09:00, 14:00, and 21:00 America/Caracas.
- [x] Confirmed savings goals with linked “use goal funds to register expense” flow.
- [x] Confirmed date-range PDF reports (maximum one year, USD default).
- [x] Confirmed Cherry Cola `#4A0B18` and Apple Green as global UI direction.
- [x] Accepted ADR 007 for the restructuring decisions.
- [x] Added `MoneyConversion` and explicit missing-BCV failure behavior.
- [x] Connected income and expense registration to the normalizer through DI.
- [x] Added nullable transaction conversion snapshots (`amount_usd`, source, observed time).
- [x] Updated USD reporting aggregates to prefer the stored snapshot and fall back to legacy math.
- [x] Added hand-written migration `0008_add_transaction_conversion_snapshot` (not executed).
- [x] Made manual rate input optional at the income/expense API boundary; legacy values are accepted but ignored by the new DI path.
- [x] Mapped missing BCV rates to an explicit HTTP 422 response for income/expense registration.
- [x] Added monthly/biweekly budget period metadata with deterministic 1–15 and 16–end date bounds.
- [x] Added manual USD budget funding allocations with source and note, repository support, DI, API endpoint, and detail response.
- [x] Added migration `0009_add_budget_periods_and_funding` (not executed).
- [x] Added optional expense-to-budget link with date coverage validation and migration `0010_add_transaction_budget_link` (not executed).
- [x] Added budget-period selection to budget detail queries so monthly and either biweekly window can be reviewed separately.
- [x] Normalized savings contributions in VES/USD/USDT, persisted their USD snapshots, and made savings transactions reduce account balances.
- [x] Added migration `0011_add_savings_conversion_snapshot` (not executed).
- [x] Added explicit savings withdrawals with signed goal history, atomic account credit, insufficient-funds validation, and migration `0012_add_savings_entry_type` (not executed).
- [x] Added atomic goal-funded expense registration, preserving the withdrawal entry link on the expense transaction, with migration `0013_link_savings_funded_expenses` (not executed).
- [x] Added custom date-range reports capped at one year, selectable USD/USDT/VES output, JSON endpoint, and shared PDF renderer.
- [x] Added automatic expense-to-budget selection by date, prioritizing a matching biweekly plan over a monthly plan, with explicit override validation.
- [x] Added planned, funded, and total budget residuals to the budget detail response.
- [x] Changed currency exchange registration to compute the effective rate from outgoing/incoming amounts, require different currencies, reject insufficient source balances when available, and return the calculated rate.
- [x] Updated the market-rate job to fetch BCV USD/VES and EUR/VES plus Binance C2C USDT/VES BUY and SELL quotes, preserving prior values per source when individual calls fail.
- [x] Configured Celery beat for 09:00, 14:00, and 21:00 in America/Caracas.
- [x] Added a month-end notification task for users with VES accounts to review bank-fee differences.
- [x] Applied Cherry Cola `#4A0B18` and Apple Green tokens to the web CSS and Expo theme mirror while preserving existing theme keys for compatibility.
- [x] Connected the custom date-range report to the Expo report screen with date, currency, loading, and error controls.
- [x] Connected the custom date-range report to the web report screen with date, currency, JSON summary, and PDF download link.
- [x] Removed unsupported currencies from account, transaction, invoice, and report selection controls.
- [x] Updated the web planning screen to select monthly or biweekly periods and display planned/funded residuals.
- [x] Added typed mobile API contracts and hooks for budget plans and funding allocations.
- [x] Removed manual exchange-rate entry from the mobile transaction flow; the backend now calculates exchange rates from amounts.
- [x] Added an optional mobile budget selector for expenses; when left empty, the backend date-based budget suggestion remains authoritative.
- [x] Added optional parent category support for expense categories, preserving the existing top-level categories and allowing subcategories to be created and selected by ID.
- [x] Added migration `0014_add_category_parent` for the category hierarchy (not executed).
- [x] Added mobile savings contribution and withdrawal actions with account, currency, amount, and goal selection.
- [x] Added mobile reference-rate loading and dashboard display for the persisted BCV/Binance values.
- [x] Updated the web savings contribution flow to allow VES accounts and explain BCV normalization.
- [x] Added web withdrawal actions for savings goals using the same account and currency flow.
- [x] Added push-token registration/deactivation API, persistence migration `0015_add_push_tokens`, best-effort Expo delivery, and Expo device permission/token registration.
- [x] Verified and corrected the migration app label for `0014`/`0015`; the complete `0001`–`0015` dependency chain is internally consistent.
- [x] Added non-destructive migration `0016_backfill_usd_snapshots` for USD/USDT legacy records and VES records with a historical exchange rate; unknown VES records remain explicitly unmapped.
- [x] Added read-only command `python manage.py audit_finance_legacy [--json]` to quantify unmapped snapshots, unsupported currency values, and migration status.
- [x] Extended date-range JSON/PDF/mobile reports with original-currency totals alongside converted totals.
- [x] Added separate exchange out/in totals by original currency to date-range JSON/PDF/mobile reports.
- [x] Added conversion-source, pair, and applied-rate metadata to date-range JSON/PDF/mobile reports.
- [x] Added latest persisted BCV/Binance/EUR reference observations to date-range JSON/PDF/mobile reports.
- [x] Added budget planned/actual/residual summaries to date-range JSON/PDF/mobile reports using linked expense budgets.
- [x] Added savings-goal target, contributed, and remaining summaries to date-range JSON/PDF/mobile reports, including signed withdrawals.
- [x] Added account balances by original currency and selected-currency equivalent to date-range JSON/PDF/mobile reports.
- [x] Expanded the web custom-period panel from a summary line into detailed tables for currencies, budgets, goals, exchanges, accounts, and rates.
- [x] Removed unsupported currencies from recurring-transaction and manual exchange-rate selection UIs.
- [x] Updated budget creation copy to describe the funding amount as money available for the budget rather than an expected income.
- [x] Added `ConversionSource.LEGACY_EXCHANGE_RATE` so backfilled VES snapshots remain readable through the domain repository.
- [x] Documented the legacy currency/data policy in `docs/legacy-finance-data-policy.md`.
- [x] Added reproducible validation instructions in `docs/finance-validation-runbook.md`.
- [x] Corrected date-range report execution order and excluded unmapped legacy currencies from converted totals.
- [x] Removed the obsolete mobile manual-rate state and aligned transaction types with savings withdrawals.
- [x] Removed manual rate entry from web income, expense, and exchange forms; exchange now submits both amounts so the backend calculates the effective rate.
- [x] Restricted the mobile exchange source selector to compatible accounts with a positive balance; destination accounts remain limited to compatible currencies.
- [x] Restricted the web exchange source auto-selection to a compatible account with positive funds and kept destination selection currency-compatible.
- [x] Made the exchange backend reject a source account when its balance cache has no positive funds for the selected currency, closing the UI-only validation gap.
- [x] Preserved legacy dashboard account fields while adapting mobile consumers to the new multi-currency account balance shape.
- [x] Aligned the mobile dashboard with the backend dashboard contract and added per-account multi-currency balances to the dashboard response.
- [x] Removed the obsolete 50/30/20 dashboard output that inferred category values from aggregate spending, and added savings-withdrawal rendering to the web dashboard.
- [x] Removed the obsolete 50/30/20 recommendation pills from web budget planning; remaining pills show only actual assigned/residual budget values.

## In progress

- [x] Map legacy transaction, expense, budget, savings, invoice, rate, and report data to the target model; the local database audit found no existing records requiring conversion.
- [x] Define compatibility fields and hand-written migration sequence; the local database now has migrations `0001` through `0021` applied.
- [x] Add the canonical conversion snapshot contract.

## Pending implementation order

1. Verify Expo dependency lockfile/build (complete) and test device permission/token acquisition in a development build; backend delivery and persistence are prepared.
2. [x] Update remaining web and Expo screens to consume the new expense and exchange contracts; report, budget period, category, savings, mobile rate displays, web creation forms, dashboard, and web transaction editing are aligned. Backend edit payloads retain legacy rate fields for historical compatibility.
3. Run `audit_finance_legacy --json` after applying migrations (complete for the local empty database); no unsupported currency or unmapped VES archive action is required for the current database.
4. Review any remaining legacy models and fields only after all consumers and migrations are verified.
5. Execute `docs/finance-validation-runbook.md` and record all required evidence.

## Safe continuation point

If work stops here, continue with item 1 above. Do not delete legacy models or run database migrations automatically. Review ADR 007, `docs/finance-restructuring-plan.md`, and `docs/legacy-finance-data-policy.md` first.

## Validation status

- `git diff --check` passes.
- Changed Python modules and migrations pass syntax compilation with Python 3.9.6 using an external pycache directory.
- Web and mobile transaction forms no longer contain manual-rate creation fields; static review confirms no obsolete rate handler remains in those creation forms.
- Web dashboard references to the removed 50/30/20 widget were removed and its missing-budget error path was rechecked.
- Web transaction editing no longer exposes a manual rate field; the API field remains available only for legacy clients and historical compatibility.
- Web transaction history now labels and signs savings withdrawals as outgoing movements.
- Corrected savings milestone notifications to aggregate persisted USD snapshots across VES/USD/USDT, subtract withdrawals, and avoid duplicate alerts.
- Corrected manual account-balance refresh and savings-goal auto-completion to include signed savings contributions and withdrawals consistently.
- Prevented unmapped legacy VES savings entries from being interpreted as USD when validating withdrawal capacity.
- Added a public Binance P2P search fallback for BUY/SELL reference rates when the primary quote endpoint fails.
- Tightened Binance quote parsing to accept only price fields, avoiding accidental use of unrelated amount values.
- Corrected report savings-goal remaining balances to include all signed contributions and withdrawals through the report end date.
- Updated the in-memory savings repository fake to use USD snapshots and signed withdrawal semantics like the production repository.
- Updated the Expo SDK 57 notification handler to use the documented banner/list behavior fields and pinned `expo-notifications` to the SDK 57 recommended `~57.0.26`; lockfile installation remains pending because Node/pnpm are unavailable here.
- Documented the required manual EAS project linkage and safe lockfile regeneration procedure in the validation runbook.
- Expanded `audit_finance_legacy` to report legacy expenses, budgets, accounts, invoices, user/market rates, and monthly snapshots in addition to transactions and savings.
- Automated pytest and Ruff could not run in this environment because `uv`, `.venv/bin/pytest`, `.venv/bin/ruff`, and the global `pytest` module are unavailable; the project requires Python 3.12.
- Direct environment verification confirms Python 3.9.6 is active, Django/pytest/Ruff are unavailable, and `frontend/pnpm-lock.yaml` is present; runtime checks remain delegated to the validation runbook.
- Static audit confirms all 19 migration files have resolvable dependencies, all Python sources compile, and no manual-rate or unsupported-currency selection controls remain in the new transaction UI; the dependency checker reports zero missing migration references.
- Focused budget-scope regression test is present in `tests/unit/application/test_budget_actuals.py`; it cannot be executed until the Python 3.12 test environment is installed.
- Set SQLite as the development settings default, while preserving explicit PostgreSQL selection through `USE_SQLITE=false` or `DATABASE_URL`.
- Replaced the legacy extended-summary placeholder for completed savings goals with a real month-filtered database count.
- Removed the remaining 50/30/20 calculation and field from the budget detail DTO, API schema, and use case.
- Clarified that the retained budget `income_usd` storage field is a legacy compatibility name for optional available funds, not expected income.
- Corrected monthly USD aggregates to include both salary and extra income entries; `is_base_salary` remains classification metadata rather than an exclusion filter.
- Static search confirms salary-only filtering remains limited to `get_base_salary_by_period`; monthly totals and trend series use the complete income transaction set.
- Corrected the daily cashflow calendar to prefer persisted USD conversion snapshots, matching monthly totals and period reports, with focused regression coverage.
- Prevented converted reports and budget actuals from treating unmapped legacy VES rows as USD; only a persisted snapshot or a positive historical rate is accepted.
- Fixed the daily notification task's savings milestone path by importing its notification model before deduplication checks.
- Added static and focused unit coverage for snapshot-aware cashflow and unmapped VES report exclusion; runtime execution remains pending until project dependencies are installed.
- Preserved safe legacy USD/USDT savings-goal totals in reports while leaving VES entries without a historical conversion unmapped.
- Updated the main API documentation examples and budget contract to describe VES/USD/USDT, computed exchange rates, optional legacy rate fields, and monthly/biweekly funding metadata.
- Removed the synthetic 500 USD budget from monthly summaries and made `budget_usd` mandatory at the new budget command/API boundary; dashboard summaries now read the configured monthly plan or report zero when none exists.
- Wired transaction editing through the same USD normalizer used by new income/expense registration, so changing an amount or currency refreshes its conversion snapshot; legacy manual-rate edits remain compatible only when the normalizer is not injected.
- Exposed `amount_usd` and `conversion_source` in transaction list responses and made the web history prefer the persisted snapshot over recalculating from a legacy rate.
- Made daily and month-end notification tasks derive their calendar date from `America/Caracas`, matching the Celery Beat schedule even when workers run in UTC.
- Added non-destructive migration `0017_backfill_account_balance_cache` to rebuild each account's original-currency balance from the canonical transaction ledger before exchange-source validation is used.
- Extended `audit_finance_legacy --json` to report migrations `0017`/`0018` and accounts with an empty balance cache.
- Removed the domain and database default of `500 USD` for budgets; migration `0018_require_explicit_budget_amount` preserves existing values while requiring future budget creation to provide the amount explicitly.
- Added market-rate `status` and `error` persistence; failed BCV/Binance fetches are recorded without replacing successful conversion candidates, via migration `0019_add_market_rate_status`.
- Updated Expo rate cards and date-range report reference observations to consume `currency_pair`, nullable rates, and failure status/error instead of the obsolete `currency`/`created_at` contract.
- Added a mobile budget-planning screen with manual USD amount, monthly/biweekly period selection, funding-reference fields, and optional available-funds allocation by source; it is reachable from the dashboard while remaining hidden from the main tab bar.
- Updated the web budget creation flow to persist available funds through the funding-allocation endpoint with an explicit source, then reload the complete budget detail instead of rendering the incomplete creation response.
- Added web parent-category selection for subcategories and enforced parent-category ownership in the backend before saving the hierarchy.
- Added mobile category/subcategory creation from the expense flow, with parent selection and category refresh when returning to the transaction form.
- Re-ran the dependency-free validation on 2026-11-28: `compileall=pass`, `git diff --check=pass`, 19 migrations discovered, and the AST dependency audit returned zero missing references. This confirms source and migration-link integrity only; it does not replace Python 3.12 runtime tests or the disposable database rehearsal.
- Initial environment check on 2026-11-28 found only Python 3.9.6 and no `python3.12`, `uv`, Node, pnpm, Django, or pytest; the later isolated `uv` environment and runtime evidence are recorded below. Frontend gates remain pending.
- Installed an isolated Python 3.12.16 environment with `uv` and ran Ruff plus the backend suite. Ruff passes and all 235 tests pass with `DEBUG=0`; the default shell value `DEBUG=release` must be overridden because it is not a valid boolean for `python-decouple`.
- Fixed the Django `Coalesce` import, updated stale exchange/savings test expectations to match atomic exchange edits and available-balance semantics, and made development settings recognize `sqlite://` URLs as SQLite by default.
- Completed a disposable SQLite rehearsal on 2026-11-28: all migrations `0001` through `0019` applied successfully and `audit_finance_legacy --json` reported `restructuring_pending=0`, zero empty balance caches, and zero legacy/unmapped records in the empty rehearsal database.
- Corrected development settings so an explicit `DATABASE_URL=sqlite:///...` is honored as the disposable database path instead of silently falling back to the project `db.sqlite3`.
- Rehearsed the conversion and balance backfills with synthetic legacy rows: USD income became `amount_usd=100` with `fixed_parity`, VES income became `amount_usd=100` with `legacy_exchange_rate`, and the account cache became `{"USD": "80.00", "VES": "3600.00"}` without double-subtracting the unmatched legacy savings deposit. The audit correctly surfaced that one savings record still has no linked ledger transaction for policy review.
- Synchronized `frontend/pnpm-lock.yaml` through pnpm to include `expo-notifications@~57.0.26`; `pnpm install --frozen-lockfile`, TypeScript `--noEmit`, and Expo public config all pass. A temporary Expo web export also completed successfully with 26 static routes.
- Fixed the missing `BudgetFundingAllocation` TypeScript import in the API client; frontend type checking now passes.
- Validated Expo native generation in a temporary copy with `expo prebuild --no-install` for iOS and Android. Added `expo-system-ui@~57.0.4` after prebuild identified that `userInterfaceStyle` otherwise would be ignored; the second prebuild completed without that warning.
- Audited the project `db.sqlite3` before changing its schema: it contained zero accounts, transactions, savings entries, rates, budgets, invoices, and unsupported currency records. Created `/tmp/life-admin-db.sqlite3.before-restructuring`, applied migrations `0016`–`0019`, and re-ran the audit; all 12 restructuring migrations then reported applied with zero pending records.
- Added `docs/native-push-validation.md` with the EAS linking, development-build, permission, token, deactivation, and month-end VES notification acceptance checklist. The only remaining evidence requires the owner's Expo account/project and a physical device.
- Django system checks report zero issues, `showmigrations life_admin` marks every migration `0001`–`0019` as applied, and `git diff --check` remains clean.
- Confirmed `frontend/eas.json` already contains a reproducible `development` profile with a development client and Android APK output; only EAS project linking and physical-device push acceptance remain external.
- Centralized the finance calendar clock in `application.clock.local_date()` and updated dashboards, reports, projections, invoice aging, balance history, API defaults, recurring execution, and monthly series to use `America/Caracas` consistently.
- Added matching `America/Caracas` date helpers to web and Expo clients and replaced finance planning, dashboard, report, cashflow, income, expense, exchange, savings, and mobile transaction date defaults that depended on the browser/JS host timezone.
- Updated recurring-transaction and month-end snapshot Celery tasks to use the centralized Caracas date instead of the worker host's `date.today()`.
- Updated new-user onboarding defaults to create VES/USD/USDT-capable cash and bank accounts plus the nine agreed top-level expense categories; existing user data is untouched.
- Hardened exchange editing: paired legs are validated reciprocally, account/currency changes are rejected, date and amount/rate changes are persisted atomically to both legs, and incomplete legacy pairs return an explicit error.
- Added atomic exchange reversal: reversing either leg creates a reciprocal compensating pair with linked IDs, shared date, and preserved currencies/rates; pair deletion now validates reciprocal ownership before removal.
- Fixed PDF report section rendering so original-currency and exchange tables are emitted independently of account balances, avoiding missing sections and unbound-section failures.
- Centralized budget actual calculation so expenses explicitly linked to another monthly or biweekly plan are excluded, while unlinked legacy expenses remain counted in their matching date period; added regression coverage for cross-plan double counting.
- Aligned date-range report budget totals with the same period/link rules, so unlinked expenses in a plan's dates are included and expenses assigned to another plan are excluded; added focused report coverage.
- Extended the dashboard budget summary contract with available funds, planned/funded/budget residuals, and unbudgeted expense totals; web and Expo dashboard cards now display these values.
- Added user-scoped update and delete flows for budget funding allocations, including repository methods, API routes, client helpers, web controls, and focused application coverage.
- Added the same funding allocation edit/delete experience to the Expo planning screen, including reload of the selected monthly/biweekly plan and confirmation before deletion.
- Updated funded budget residuals to subtract net savings contributions in the period (and restore funds for savings withdrawals), matching the rule that saving money reduces what remains available for spending.
- Removed the implicit `500 USD` fallback from savings-distribution suggestions; the available amount must now be supplied explicitly by the user.
- Added a `400 Bad Request` response for malformed savings-distribution amounts instead of allowing an unhandled decimal parsing error.
- Migrations `0008` through `0019` are prepared but have not been applied.
- Documented `GET /finance/market-rates/latest`, including nullable failed observations and the BCV/Binance 09:00, 14:00, and 21:00 Caracas schedule.
- Rechecked market-rate consumers after the nullable `rate` contract change; no stale `currency` or `created_at` field access remains in the rate cards, API client, report, or repository mappings.
- Static validation after the documentation and contract audit passes: Python compilation, `git diff --check`, and migration dependency audit (19 migrations, zero missing references).
- Expanded `audit_finance_legacy --json` to report every restructuring migration from `0008` through `0019`, plus applied and pending counts, so continuation can distinguish an unapplied schema from a data issue.
- Linked new savings contribution transactions to their source deposit and hardened migration `0017` to include legacy savings records without a ledger transaction while matching the pre-link transaction shape to avoid double subtraction; added focused unit coverage for the link.
- Extended the legacy audit with `savings.without_linked_ledger_transaction`, making the migration `0017` reconciliation scope visible before any archival decision.
- Replaced browser-local date arithmetic in invoice aging and savings-goal projections with the shared Caracas calendar helpers.
- Marked the restructuring plan's implementation observations as historical baseline and linked it to the live progress ledger, preventing stale planning notes from being treated as current gaps.
- Changed invoice and lightweight-expense creation defaults to VES in API/application contracts.
- Updated invoice payment processing to normalize VES/USD/USDT expenses through the canonical converter and persist invoice plus ledger expense atomically.
- Mapped missing-BCV failures from VES invoice payment processing to HTTP 422 instead of allowing an unhandled exception to become a server error.
- Removed the unreferenced Expo `index.ts` and placeholder `App.tsx` bootstraps; `expo-router/entry` and `frontend/app/` are now the single mobile/web entry path.
- Replaced the remaining mobile/app-shell purple backgrounds with Cherry Cola `#4A0B18`, including the Android adaptive icon background and finance/auth navigation surfaces.
- Updated web theme labels and token comments to call the default palette Cherry Cola while retaining legacy theme keys for compatibility.
- Fixed the daily budget-alert task to pass `GetBudgetPlanQuery` to its use case; the previous invalid call was swallowed and prevented budget notifications from being generated.
- Updated savings-milestone notifications to use safe 1:1 USD/USDT legacy fallbacks while leaving VES records without a snapshot unmapped.
- Added explicit 404/403/422 handling to the savings-contribution endpoint for missing accounts, ownership failures, invalid amounts, unsupported conversion state, and missing BCV rates.
- Added missing-BCV handling to savings withdrawals so an unavailable VES conversion returns 422 instead of an unhandled server error.
- Connected recurring transaction generation to the USD normalizer so VES recurring income/expenses persist BCV snapshots and are skipped for retry when no rate is available.
- Corrected recurring execution so a missing account is reported as skipped instead of advancing `last_generated` without creating a transaction.
- Removed MXN from the domain and frontend currency types, deleted the obsolete manual MXN exchange-rate field, and set database defaults to VES.
- Added migration `0020_enforce_supported_currencies` to reject unsupported existing records before applying database constraints for VES/USD/USDT to transactions, savings, expenses, invoices, recurring transactions, and debts.
- Reconciled push-token index naming and added migration `0021_add_budget_funding_index`; both migration-state differences are resolved.
- Updated API documentation, the legacy audit command, and currency tests to reflect VES/USD/USDT as the complete allowed set.
- Added a dependency-free static validation fallback to the runbook so migration and syntax evidence can be reproduced before the Python 3.12 environment is installed.
- Final backend validation after the currency change: all 235 tests pass, Ruff passes, Django system checks pass, `makemigrations --check` reports no changes, and `audit_finance_legacy --json` reports all restructuring migrations through `0021` applied with zero unsupported currency values. Frontend TypeScript `tsc --noEmit` also passes.

## Current status

The conversion, budget-period, expense matching, savings contribution/withdrawal, linked goal-funded expense, exchange, rate-job, VES fee-review, shared color-token, date-range report/PDF, push delivery, non-destructive snapshot and balance-cache backfills, mobile dashboard, and web dashboard foundations are implemented in source. Disposable SQLite migrations through `0021` pass, and a separate rehearsal confirms that `0020` blocks before schema changes when unsupported currency data exists. The project database was audited with zero finance records, backed up to `/tmp/life-admin-db.sqlite3.before-currency-removal`, and migrated through `0021`. `makemigrations --check` passes after reconciling the push-token index name and adding the budget-funding lookup index. The remaining external gate is device push acceptance in EAS.
