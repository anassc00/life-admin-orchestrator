# Changelog
All notable changes to this project will be documented in this file.
This project adheres to [Semantic Versioning](https://semver.org/).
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
