# Changelog
All notable changes to this project will be documented in this file.
This project adheres to [Semantic Versioning](https://semver.org/).
---

## [2.0.0] - 2026-07-05

### New Features
- Added debt module (BL2): `Debt` and `DebtPayment` entities with full CRUD, compound-interest projection, and 7 new endpoints (`POST/GET /api/finance/debts`, payments sub-resource, projection endpoint)
- Net worth now subtracts USD/USDT outstanding debt balances — `NetWorthResponse` gains `gross_assets_usd` and `liabilities_usd` fields
- Added in-app notification system (BL1): `Notification` entity, 4 use cases, `GET /api/notifications/`, mark-read and mark-all-read endpoints, automatic 90-day cleanup via Celery
- Added market rates auto-fetch (BL3): `MarketRate` entity sourced from BCV (dolarapi.com), Celery beat task running 3×/day, `GET /api/finance/market-rates/latest`, 30-day auto-cleanup
- Added token authentication: `APITokenModel`, `BearerTokenMiddleware`, `POST /api/v1/auth/token` and `DELETE /api/v1/auth/token` endpoints
- Added CORS support with `django-cors-headers`; versioned `/api/v1/` mount alongside existing `/api/` for template compatibility
- Added Expo React Native scaffold (`frontend/`): feature-based architecture, typed API client, token storage via `expo-secure-store`, screens for login, dashboard, finance, and profile

### Internal
- Extracted all inline CSS to `static/css/tokens.css`, `layout.css`, and `components.css`; introduced CSS custom properties for all colors, spacing, and radii
- Added 3-theme selector (`dark-purple`, `light`, `midnight`) persisted in `localStorage`
- Added site footer with author attribution across all pages
- Created 4 subagents: `arch-reviewer`, `test-runner`, `migration-auditor`, `api-contract-checker`
- Migrated 10 skills from `.claude/commands/` to `.claude/skills/<name>/SKILL.md` format; added `/feature-plan` and `/code-review` skills; consolidated duplicate `skill-factory`/`create-skill`
- Added `docs/architecture.md` as single source of truth for layer rules, naming conventions, and commands
- Added ADRs 001–006 in `docs/adr/`
- Migrated frontend from npm to pnpm; removed `package-lock.json`, committed `pnpm-lock.yaml`
- Updated `pre-commit-hooks` to v5.0.0, `ruff-pre-commit` to v0.8.4; added `check-added-large-files` hook; removed mypy from pre-commit (pre-existing type debt tracked separately)
- Added GitHub Actions CI workflow (lint, type-check, migration check, tests)
- Added `InMemoryDebtRepository` and `InMemoryDebtPaymentRepository` to `tests/fakes/repositories.py`

---

## [0.4.2] - 2026-06-07

### Internal
- Squash migrations 0002–0017 into a single initial migration (0001_initial.py)
- Add IMPROVEMENTS.md, PENDING_TASK.md, and *.dump to .gitignore; remove IMPROVEMENTS.md from git tracking

---

## [0.4.1] - 2026-05-29

### Internal
- Add pre-commit hooks: ruff lint+format, debug-statements, trailing-whitespace, no-commit-to-main, check-migrations, and mypy on pre-push stage
- Add pre-commit>=3.7 to dev dependencies
- Fix ruff baseline: remove duplicate DTOs, consolidate imports, noqa annotations, move logger after imports
- Apply ruff format and import sorting across all source files

---

## [0.4.0] - 2026-05-28

### New Features
- ExecuteRecurringResponse now includes `skipped` count alongside `created` for observability of failed recurring transaction entries

### Bug Fixes
- Fix `Case/When` ORM expression in `get_monthly_totals_usd`, `get_expenses_by_category_usd`, and `get_monthly_series` — `exchange_rate=0` no longer causes a DB division-by-zero error or silently excludes rows from `SUM()`
- Remove unused `Q` import from `get_total_deposited_usd`

### Internal
- Log failed recurring transaction entries with `logger.error` instead of silently swallowing exceptions (CQ-1)
- Remove all intra-function `from uuid import UUID` redundant imports across `views.py` (CQ-2)
- Consolidate scattered `django.db.models` imports to module level in `repositories/finance.py` (CQ-3)
- Fix `_to_entity` type annotation: `dict[str, str]` → `dict[str, str] | None` (CQ-4)
- Add 10 regression tests for `exchange_rate=0` guard across all three affected repository methods (BUG-1.4)

---

## [0.3.0] - 2026-05-26

### New Features
- DB7: add MonthlySnapshot entity, MonthlySnapshotRepository, and GenerateMonthlySnapshotUseCase for materialising monthly financials
- DB7: add POST /api/finance/snapshots/generate endpoint (idempotent, supports manual back-fill and correction)
- DB7: add generate_monthly_snapshot Celery beat task (runs 1st of each month for the previous month across all users)
- DB7: update GetAnnualReportUseCase to read closed months from snapshot cache with live-aggregation fallback for the current month

### Internal
- DB7: add MonthlySnapshotModel and migration 0016 (monthly_snapshots table with unique_together on user_id, year, month)
- Mark DB7 as completed in IMPROVEMENTS.md

---

## [0.2.0] - 2026-05-18

### New Features
- DB4: add expense_category_id FK on ExpenseModel with automatic resolution in CategorizeExpenseUseCase
- DB2: add idempotency guard in ExecuteRecurringTransactionsUseCase to prevent duplicate transactions

### Internal
- DB1: enforce NOT NULL on Invoice.user_id and Expense.user_id with backfill migration (0013)
- DB5: add composite index (account_id, user_id) on TransactionModel (migration 0013)
- DB3: mark Transaction.category as deprecated with removal plan for v2.0
- DB6: add ADR 005 documenting balance cache design decision
- Migration 0015: fix ExpenseModel invoice related_name
- Add 6 unit tests for recurring transactions idempotency

### Docs
- Update IMPROVEMENTS.md with DB audit results and backlog items DB7-DB9
