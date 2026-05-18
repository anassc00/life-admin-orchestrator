# Changelog
All notable changes to this project will be documented in this file.
This project adheres to [Semantic Versioning](https://semver.org/).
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
