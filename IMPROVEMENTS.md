# Code Audit — Bugs & Issues

_Reviewed 2026-05-28. Covers all Python source files in `adapters/`, `application/`, `config/`, `domain/`, `infrastructure/` (excluding migrations), and `tests/`._

---

## BUGS (runtime impact)

### BUG-1 — Django `Case` ORM expression is silently broken (null/zero exchange rate guard never fires)

**Files:** `infrastructure/repositories/finance.py` — lines 261–265, 302–306, 344–348

**Description:**
The three `safe_exchange_rate`/`safe_rate` expressions are constructed like this:

```python
safe_exchange_rate = Case(
    default=F("exchange_rate"),
    condition=Q(exchange_rate__isnull=True) | Q(exchange_rate=0),
    then=Value(1.0),
)
```

This is **wrong**. Django's `Case` expects `When(...)` objects as positional arguments. Passing `condition=` and `then=` as keyword arguments causes them to land in `**extra`, where they are silently ignored. The generated SQL has no `WHEN` clause — it is equivalent to `CASE ELSE exchange_rate END`, i.e., just the raw field value.

**Impact:**
- If `exchange_rate` is `NULL` in the DB → `amount / NULL = NULL` → row is silently excluded from `SUM()` → USD totals are silently understated.
- If `exchange_rate` is `0` → **database division-by-zero error** at runtime.

Affects `get_monthly_totals_usd`, `get_expenses_by_category_usd`, and `get_monthly_series`.

**Fix:**

```python
from django.db.models import When  # add to import

safe_exchange_rate = Case(
    When(
        Q(exchange_rate__isnull=True) | Q(exchange_rate=0),
        then=Value(Decimal("1")),
    ),
    default=F("exchange_rate"),
)
```

---

### BUG-2 — Unused `Q` import inside `get_total_deposited_usd`

**File:** `infrastructure/repositories/finance.py` — line 662

```python
def get_total_deposited_usd(self, goal_id: UUID) -> Decimal:
    from django.db.models import Q, Sum   # Q is never used here
```

`Q` is imported but not referenced anywhere in the method body. Minor, but if `Q` was intended for a filter that was later removed, the filter logic may be incomplete.

---

## CODE QUALITY ISSUES (no immediate crash, but problematic)

### CQ-1 — Silent `except Exception: pass` in recurring transaction executor

**File:** `application/use_cases/finance/execute_recurring_transactions.py` — line 43

```python
except Exception:
    # Skip failed entries; they will be retried next run
    pass
```

Failures are completely invisible. If an account is deleted or a domain rule is violated, the error is swallowed with no log, no counter increment, nothing. The `created` count returned will silently under-report skipped entries.

**Fix:** At minimum log the exception:
```python
except Exception as exc:
    import logging
    logging.getLogger(__name__).error("Failed to generate recurring tx %s: %s", rt.id, exc)
```

---

### CQ-2 — Redundant `from uuid import UUID` inside function scopes in views

**File:** `adapters/api/finance/views.py` — lines 206, 237, and ~15 other endpoints

`UUID` is already imported at module level (line 3). Every endpoint that does:
```python
from uuid import UUID
user_id = UUID(user_id_str)
```
is importing a name that already exists in scope. Line 237 goes further and imports with an alias (`_UUID`) to avoid a name clash with the function parameter, which is itself caused by the redundant import.

---

### CQ-3 — Scattered local ORM imports inside method bodies

**File:** `infrastructure/repositories/finance.py` — lines 238, 257–258, 292–299, 326–334, 652, 662, 673

Multiple repository methods re-import from `django.db.models` locally (e.g. `Case`, `ExpressionWrapper`, `F`, `Q`, `Sum`, `Value`, `When`) instead of at module level. Only `Sum` is imported at the top (line 6). This makes the imports opaque and prevents static analysis tools from detecting import errors early.

---

### CQ-4 — Incorrect type annotation on `_to_entity` default parameter

**File:** `infrastructure/repositories/finance.py` — line 100

```python
@staticmethod
def _to_entity(record: AccountModel, balance: dict[str, str] = None) -> Account:
```

The default is `None` but the type hint says `dict[str, str]`. Should be:
```python
balance: dict[str, str] | None = None
```

This will surface as a mypy error and can mislead callers about whether `None` is an accepted value.

---

## SUMMARY TABLE

| ID    | Severity | File                                           | Lines         | Description                                     |
|-------|----------|------------------------------------------------|---------------|-------------------------------------------------|
| BUG-1 | High     | `infrastructure/repositories/finance.py`      | 261–265, 302–306, 344–348 | `Case` ORM misuse — null/zero guard ignored     |
| BUG-2 | Low      | `infrastructure/repositories/finance.py`      | 662           | Unused `Q` import                               |
| CQ-1  | Medium   | `application/use_cases/finance/execute_recurring_transactions.py` | 43 | Silent `except Exception: pass`   |
| CQ-2  | Low      | `adapters/api/finance/views.py`               | 206, 237, +15 | Redundant intra-function UUID imports           |
| CQ-3  | Low      | `infrastructure/repositories/finance.py`      | 238, 257, 292, 326, 652, 662, 673 | Scattered local ORM imports     |
| CQ-4  | Low      | `infrastructure/repositories/finance.py`      | 100           | Wrong type hint `dict` instead of `dict \| None` |

---

## RESOLUTION ROADMAP

> Legend: `[ ]` pending · `[x]` resolved · `[-]` won't fix / deferred

### Sprint 1 — Critical fixes (block production data correctness)

- [x] **BUG-1.1** Fix `Case` expression in `get_monthly_totals_usd` (line 261–265)
  - Replace `Case(default=..., condition=..., then=...)` with `Case(When(..., then=Value(Decimal("1"))), default=F("exchange_rate"))`
  - Added `When` to the local `from django.db.models import ...` at line 257

- [x] **BUG-1.2** Fix `Case` expression in `get_expenses_by_category_usd` (line 302–306)
  - Same pattern as BUG-1.1

- [x] **BUG-1.3** Fix `Case` expression in `get_monthly_series` (line 344–348)
  - Same pattern as BUG-1.1; also moved `safe_rate`/`usd_expr` construction outside the loop

- [x] **BUG-1.4** Add regression tests for all three fixed methods
  - Created `tests/unit/infrastructure/test_exchange_rate_guard.py` (10 tests, all passing)
  - Covers `exchange_rate=0` for `get_monthly_totals_usd`, `get_expenses_by_category_usd`, and `get_monthly_series`: no division-by-zero, rows not silently dropped, normal rates still divided correctly

### Sprint 2 — Observability & correctness (medium priority)

- [x] **CQ-1.1** Added `logger.error("Failed to generate recurring tx %s: %s", rt.id, exc)` in `execute_recurring_transactions.py`

- [x] **CQ-1.2** Return type changed to `tuple[int, int]` (`created, skipped`); callers in views.py and tasks/finance.py and test assertions updated accordingly

- [x] **BUG-2.1** Removed unused `Q` from `from django.db.models import Q, Sum` at `get_total_deposited_usd`

### Sprint 3 — Cleanup & type safety (low priority)

- [x] **CQ-2.1** Removed all intra-function `from uuid import UUID` / `from uuid import UUID as _UUID` statements from `adapters/api/finance/views.py`; `_UUID(...)` call-sites replaced with `UUID(...)`

- [x] **CQ-3.1** Moved all scattered ORM imports to module level in `infrastructure/repositories/finance.py`
  - Consolidated into `from django.db.models import Case, DecimalField as DjDecimalField, ExpressionWrapper, F, Q, Sum, Value, When` at the top
  - Removed individual local imports throughout the file

- [x] **CQ-4.1** Fixed type annotation on `DjangoAccountRepository._to_entity`
  - Changed `balance: dict[str, str] = None` → `balance: dict[str, str] | None = None`

---

### Tracking snapshot

_Last updated: 2026-06-06 (PC-6 resolved)_

| ID      | Status   | Sprint | Notes |
|---------|----------|--------|-------|
| BUG-1.1 | resolved | 1      |       |
| BUG-1.2 | resolved | 1      |       |
| BUG-1.3 | resolved | 1      |       |
| BUG-1.4 | resolved | 1      | 10 regression tests in test_exchange_rate_guard.py |
| CQ-1.1  | resolved | 2      |       |
| CQ-1.2  | resolved | 2      | Return type → tuple[int, int]; all callers updated |
| BUG-2.1 | resolved | 2      |       |
| CQ-2.1  | resolved | 3      |       |
| CQ-3.1  | resolved | 3      |       |
| CQ-4.1  | resolved | 3      |       |
| PC-6    | resolved | 3      | .github/workflows/ci.yml — 4 parallel jobs |

---

## PRE-COMMIT HOOKS — Proposal

_Proposed 2026-05-28. No `.pre-commit-config.yaml` exists yet._

### Context

The project already has `ruff` (lint + format) and `mypy` (type checking) configured in `pyproject.toml`, and `pytest` as the test runner. The goal is to enforce these automatically on every commit so that issues like BUG-1 (silent ORM misuse) and CQ-1–4 (imports, type hints) are caught before they land in history.

### Proposed hooks

#### Hook 1 — `ruff check --fix` (lint, auto-fixable)

```yaml
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v0.4.0   # pin to match pyproject.toml `ruff>=0.4`
  hooks:
    - id: ruff
      args: [--fix]
```

**What it catches:** unused imports (F401 — would have caught BUG-2 and CQ-2/CQ-3), undefined names, import order, pyupgrade patterns.
**Cost:** ~200 ms on this codebase. Auto-fixes most issues in place.

---

#### Hook 2 — `ruff format` (formatting)

```yaml
    - id: ruff-format
```

**What it catches:** inconsistent indentation, trailing whitespace, blank lines. Keeps diffs clean and removes formatting noise from code reviews.
**Cost:** ~100 ms. Non-destructive (only whitespace).

---

#### Hook 3 — `mypy` (type checking)

```yaml
- repo: local
  hooks:
    - id: mypy
      name: mypy
      entry: .venv/bin/mypy
      language: system
      types: [python]
      args: [--config-file=pyproject.toml]
      pass_filenames: false
```

**What it catches:** type annotation errors (would have caught CQ-4 on the `dict | None` annotation), wrong return types, missing stubs.
**Cost:** 5–15 s (full project check). Slowest hook — consider running only on push instead of commit (see PC-3 note).
**Note:** `pass_filenames: false` is required because mypy needs the full project context to resolve cross-module types.

---

#### Hook 4 — `no-debug-statements` (built-in)

```yaml
- repo: https://github.com/pre-commit/pre-commit-hooks
  rev: v4.6.0
  hooks:
    - id: no-commit-to-branch
      args: [--branch, main]
    - id: trailing-whitespace
    - id: end-of-file-fixer
    - id: debug-statements   # catches print(), breakpoint(), pdb.set_trace()
```

**What it catches:** accidental `print()` / `breakpoint()` left in, trailing whitespace, missing newline at EOF, and direct commits to `main`.
**Cost:** < 50 ms. Zero false positives.

---

#### Hook 5 — `check-django-migrations` (local)

```yaml
- repo: local
  hooks:
    - id: check-migrations
      name: check for missing Django migrations
      entry: .venv/bin/python manage.py migrate --check
      language: system
      pass_filenames: false
      always_run: true
```

**What it catches:** model changes that were not accompanied by a migration. Prevents the "works locally, broken in prod" failure mode when `makemigrations` was forgotten.
**Cost:** 1–3 s (Django startup + migration state check). Only relevant when model files change, but `always_run: true` keeps it simple.

---

### Full `.pre-commit-config.yaml`

```yaml
# .pre-commit-config.yaml
# Install: pip install pre-commit && pre-commit install
# Run manually: pre-commit run --all-files

repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: no-commit-to-branch
        args: [--branch, main]
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: debug-statements

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: local
    hooks:
      - id: mypy
        name: mypy
        entry: .venv/bin/mypy
        language: system
        types: [python]
        args: [--config-file=pyproject.toml]
        pass_filenames: false

      - id: check-migrations
        name: check for missing Django migrations
        entry: .venv/bin/python manage.py migrate --check
        language: system
        pass_filenames: false
        always_run: true
```

---

### Decision table

| Hook | Trigger | Speed | Blocks commit? | Recommendation |
|------|---------|-------|----------------|----------------|
| ruff check + format | staged .py files | ~300 ms | Yes | **Include** |
| debug-statements / whitespace / EOF | all staged files | ~50 ms | Yes | **Include** |
| no-commit-to-branch (main) | any commit | ~10 ms | Yes | **Include** |
| mypy | always (full project) | 5–15 s | Yes on commit / No on push | **Include on pre-push** (see below) |
| check-migrations | always | 1–3 s | Yes | **Include** |

**Recommendation for mypy:** move it to `pre-push` to avoid slowing down every local commit:
```bash
pre-commit install --hook-type pre-push
```
And add `stages: [push]` to the mypy hook entry.

---

### Implementation steps

- [x] **PC-1** `pre-commit>=3.7` added to `[project.optional-dependencies] dev` in `pyproject.toml`
- [x] **PC-2** Created `.pre-commit-config.yaml` with all 5 hooks
- [x] **PC-3** mypy on `stages: [pre-push]` — does not slow down local commits
- [x] **PC-4** `pre-commit install && pre-commit install --hook-type pre-push` — hooks live in `.git/hooks/`
- [x] **PC-5** Baseline fixed: 63 ruff auto-fixes, 31 files formatted, 13 manual fixes (duplicate DTOs removed, noqa annotations, Decimal import, unused variables)
- [x] **PC-6** Add `pre-commit run --all-files` to CI pipeline (GitHub Actions / equivalent)
  - Created `.github/workflows/ci.yml` with four parallel jobs: `lint`, `type-check`, `migrations`, `test`
