# ADR 005 — Materialised Balance Cache in AccountModel

**Date:** 2026-05-17
**Status:** Accepted

---

## Context

Multi-currency accounts require knowing the current balance for every currency on each dashboard load (`GET /api/finance/accounts/`). The naive approach — aggregating all transactions per account on every request — grows O(n) with transaction history. For a user with years of data this becomes measurable latency.

Several alternatives were considered:

| Option | Pros | Cons |
|--------|------|------|
| **Redis cache** | Fast reads, TTL-based invalidation | Adds operational overhead; cache miss on restart; needs Redis in dev and prod |
| **PostgreSQL materialised view** | Native DB feature | Not supported in SQLite (dev environment); DDL complexity; stale until manually refreshed |
| **Nightly Celery snapshot** | Simple task | Balance is stale all day; wrong for intra-day checks |
| **Running total with DB triggers** | Consistent | Django ORM has no trigger support; breaks portability |
| **Synchronous write-through cache** | O(1) reads, always consistent | One extra SELECT + UPDATE on every transaction write path |

---

## Decision

Materialise the per-currency balance as a `JSONField(default=dict)` on `AccountModel` (field: `balance_cache`).

**Storage format:** `{"USD": "1234.56", "VES": "98765432.00"}` — values are string-encoded Decimal to avoid JSON `float` rounding loss.  Callers must `Decimal(value)` before arithmetic.

**Update strategy:** Synchronous write-through in `DjangoTransactionRepository._refresh_balance_cache(account_id)`, called after every `save`, `delete`, `save_exchange_pair`, and `delete_pair`.  The method:
1. Fetches the account's `supported_currencies`.
2. Runs two SUM aggregations (income types vs. expense types) per currency.
3. Writes the result back with `AccountModel.objects.filter(pk=…).update(balance_cache=…)`.

**Recovery path:** `POST /api/finance/accounts/refresh-balances` recomputes all caches from scratch using the same aggregation.  Used after data migrations or if a process crash leaves the cache stale.

**Initialisation:** When a new account is created, `DjangoAccountRepository.save()` sets `balance_cache = {currency: "0.00" for currency in supported_currencies}`.

---

## Consequences

**Positive:**
- Balance reads are O(1) — a single row fetch with no aggregation.
- No external cache infrastructure required.
- Works identically in SQLite (development) and PostgreSQL (production).
- Recovery from inconsistency is simple and idempotent.
- The write overhead (one extra SELECT + UPDATE per transaction write) is negligible at current data volumes.

**Negative:**
- **Brief inconsistency window:** if the process dies between `TransactionModel.save()` and the subsequent `_refresh_balance_cache()` call, the cached balance is stale until the next write or a manual refresh.  This is acceptable for a personal finance app where eventual consistency is tolerable.
- **String-encoded values:** callers must remember to parse `Decimal(balance_cache[currency])` before arithmetic; raw JSON `float` comparisons will fail silently.
- **Write amplification:** every transaction write now touches two tables (transactions + accounts).  Under heavy concurrent write load this could become a bottleneck, but is not a concern at current scale.
- **Currency addition:** if `supported_currencies` is extended on an existing account, the new currency will not appear in `balance_cache` until the next write or a manual refresh.  `list_by_user()` returns `balance_cache or {}` so missing currencies surface as absent keys, not errors.
