# ADR 006 — Debt Module Design

**Date:** 2026-07-05
**Status:** Accepted

---

## Context

The application models only assets (Account balances). Net worth is therefore overstated — informal debts, bank loans, and credit card balances are ignored. Sprint 7 (BL2) adds a `Debt` + `DebtPayment` module and integrates it into net worth.

Three non-obvious decisions needed alignment before implementation.

---

## Decision 1 — `outstanding_balance` as a materialised field

**Options considered:**

| Option | Pros | Cons |
|---|---|---|
| Compute from payment history on read | Always accurate, no sync issues | Aggregation query on every net-worth call; complex for projection |
| Materialise on `DebtModel.outstanding_balance` (chosen) | O(1) read; mirrors ADR-005 balance-cache pattern | Must update atomically on every payment/deletion |

**Decision:** Store `outstanding_balance: Decimal` on `DebtModel`, updated by the use case on every `RegisterDebtPayment` / `DeleteDebtPayment`. When `outstanding_balance` reaches `0`, the use case auto-transitions `status → PAID`. Uses `model_copy(update={...})` in the entity, persisted via `DjangoDebtRepository.save()`.

---

## Decision 2 — Non-USD debt excluded from net worth

**Options considered:**

| Option | Pros | Cons |
|---|---|---|
| Convert VES/MXN debts using user-configured rates | Accurate multi-currency liabilities | Requires the user to have set exchange rates; fails silently if not set |
| Only USD/USDT debts subtracted from net worth (chosen) | Consistent with existing `GetNetWorthUseCase` policy for assets | VES/MXN debts are tracked but do not affect the USD net-worth figure |

**Decision:** Follow the same policy as account balances. `GetNetWorthUseCase` sums `outstanding_balance` for `currency in (USD, USDT)` debts only. Non-USD debts appear in `GET /api/finance/debts/` but are excluded from the net-worth calculation until a multi-currency rate conversion feature is added. The `NetWorthResponse` exposes `liabilities_usd` (USD/USDT only) alongside `gross_assets_usd` and the updated `total_usd` (= gross_assets − liabilities).

---

## Decision 3 — Debt lives inside the `finance` module

**Options considered:**

| Option | Pros | Cons |
|---|---|---|
| New top-level module (`domain/entities/debts.py`, `adapters/api/debts/`) | Cleaner separation, parallel to `notifications` | Spreads small entity across many new files; debts are finance objects |
| Extend existing `finance` module (chosen) | No new adapter router; entities/repos alongside accounts/savings | `finance` module is already large (54 use cases) |

**Decision:** `Debt` and `DebtPayment` entities go in `domain/entities/finance.py`. Their repository ABCs go in `domain/repositories/finance.py`. Use cases in `application/use_cases/finance/`. Endpoints under the existing `finance` router in `adapters/api/finance/views.py`. ORM models in `infrastructure/django_app/models/finance.py`.

---

## Consequences

**Positive:**
- Net worth now reflects true financial position (assets − liabilities).
- Projection use case enables planning multi-payment debt pay-off strategies.
- Consistent with ADR-005 materialised-cache pattern — no new architectural precedent.

**Negative:**
- `GetNetWorthUseCase` gains a `DebtRepository` dependency → `GetFinanceDashboardUseCase` DI signature also changes.
- Non-USD debt users see their liabilities in the debt list but not subtracted from net worth (documented limitation).
- `NetWorthResponse.total_usd` semantics change (was gross assets, now net = assets − liabilities). Additive change; no field removed.
