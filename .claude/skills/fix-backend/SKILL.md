---
name: fix-backend
description: >
  Backend bug fixer for life-admin-orchestrator. Use when the user pastes a stacktrace
  or error log, reports a failing Django Ninja endpoint, a broken Celery task, a
  Pydantic validation error, or unexpected behavior in any Clean Architecture layer.
---

# fix-backend

Diagnose and fix bugs respecting the dependency rule in `docs/architecture.md`.

## Process

### 1. Gather context
If the user has not provided at least one of: the exact error/stacktrace, the failing
endpoint or task name, or expected-vs-actual behavior — **stop and ask** for it. Do not guess.

### 2. Diagnose
Parse the stacktrace (file:line, exception type), read the affected files, and find the
root cause (not the symptom). Check related files across layers: use case ↔ repository ABC
↔ `infrastructure/repositories/` impl ↔ `adapters/api/*/views.py` ↔ `tests/fakes/repositories.py`.

Frequent causes in this codebase:
- Pydantic `ValidationError` → entity/DTO field contract mismatch (`domain/entities/`, `application/dtos/`)
- `AttributeError`/`TypeError` → ABC signature drifted from `Django{Concept}Repository` or fake
- ORM `DoesNotExist` leaking → repo should return `None`; the use case raises the typed domain exception
- `IntegrityError`/`OperationalError` → hand-written migration out of sync with `django_app/models/`
- Celery task failing silently → missing logging / retry config in `infrastructure/tasks/`

Report: error, file:line, root cause, affected layer(s).

### 3. Fix
Explain the fix first, then apply it minimally — no drive-by refactors, no new dependencies.
If the bug is a dependency-rule violation, fix it by moving code to the correct layer
(port ABC in domain + impl in infrastructure), never by suppressing the import.

### 4. Verify
```bash
.venv/bin/pytest tests/unit/ -q
.venv/bin/ruff check . --fix && .venv/bin/mypy .
```
Fix regressions as part of the bug fix. Then suggest a manual check (curl for endpoints,
pytest snippet for use cases, `celery call` for tasks). Never run `manage.py migrate` automatically.

Report modified files, test/lint/type status, and how to verify manually.
