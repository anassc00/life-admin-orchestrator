# ADR 007 — Finance Restructuring

**Date:** 2026-11-28
**Status:** Accepted

---

## Context

The finance module mixes original-currency transactions with USD-only budgets and reports, stores expenses through two separate models, accepts manual exchange rates, and models budgets only by calendar month. The target workflow supports VES, USD, and USDT, explicit monthly/biweekly budget periods, computed exchange rates, automatic BCV/Binance reference rates, savings goals, and date-range reports.

## Decision 1 — Preserve original money and store a conversion snapshot

Every income, expense, savings movement, and report conversion keeps the original amount and currency. When a USD equivalent is needed, the system stores the normalized amount, rate, source, and timestamp used for the calculation. USD and USDT use 1:1 normalization; VES uses the latest persisted BCV observation. If no BCV observation exists, the write fails and no incomplete record is saved.

## Decision 2 — Use one canonical transaction flow

`Transaction` is the canonical ledger for incomes, expenses, savings movements, and exchange legs. The duplicate `Expense`/`ExpenseModel` flow, manual exchange-rate inputs, and USD-only transaction assumptions will be migrated and removed after their consumers are moved to the canonical flow.

## Decision 3 — Model budgets as explicit periods with funding allocations

A budget period is monthly or biweekly, has explicit date boundaries, and is denominated in USD. Available funds are entered manually as one or more USD funding allocations (salary, savings, reserve, or another source). Planned category/subcategory allocations and executed expenses are compared within the period. The active budget is suggested automatically from an expense date, with a user override.

## Decision 4 — Record exchanges as computed, atomic operations

An exchange has different source and destination accounts and currencies, one date, an outgoing amount, and an incoming amount. The effective rate is calculated from those amounts; the user does not type it. Both linked movements and both account currency balances update atomically. No separate commission leg is created.

## Decision 5 — Collect reference rates automatically

The rate workflow runs at 09:00, 14:00, and 21:00 in `America/Caracas`. DolarAPI supplies BCV USD/VES and EUR/VES observations. Binance's public C2C/P2P feed supplies USDT/VES BUY and SELL references. A source failure preserves the last successful observation and records the failure.

## Decision 6 — Keep mobile and web as presentation clients

Expo mobile and Django web remain supported. They share the backend domain/application rules, versioned API contract, validation examples, and design tokens. Business logic and financial calculations are not duplicated in either client.

## Decision 7 — Use one report contract for dashboard and PDF

Reports accept a date range of at most one year and a selected reporting currency, defaulting to USD. The dashboard and PDF use the same query/use case so their totals and conversion provenance cannot diverge.

## Consequences

**Positive:**

- Historical values remain explainable even when market rates change.
- Account balances remain accurate by original currency while reports can normalize to USD or another selected currency.
- Monthly and biweekly planning share one period model.
- Exchange, savings, and expense actions become auditable and reversible.
- Web and mobile can evolve independently without creating different business rules.

**Negative:**

- The migration requires new columns/tables and explicit review of legacy finance data.
- Reports need explicit conversion provenance and may fail when required historical rates are missing.
- Maintaining two clients increases UI and contract-test work.
