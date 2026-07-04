# Architecture Reference — life-admin-orchestrator

Single source of truth for structure, naming, and dependency rules.
All Claude skills reference this document instead of duplicating rules.

## Layout (real paths)

```
domain/                     # Innermost layer — pure business logic
├── entities/{finance,user}.py       # Frozen Pydantic v2 models
├── exceptions/{finance,user}.py     # Typed domain exceptions
└── repositories/{finance,user,unit_of_work}.py   # ABC interfaces

application/
├── dtos/{finance,user}.py           # Command/Response DTOs (Pydantic)
├── use_cases/finance/<verb_concept>.py   # ONE FILE PER USE CASE
├── use_cases/users/<verb_concept>.py
└── agents/finance_agent.py          # Agent orchestration

adapters/api/{finance,users}/
├── views.py                # Django Ninja Router + endpoints
└── schemas.py              # Request/Response schemas (ninja.Schema)

infrastructure/
├── di.py                   # DI: stateless factories `get_<x>_use_case()`
├── repositories/{finance,user}.py   # Django{Concept}Repository impls
├── tasks/finance.py        # Celery tasks
└── django_app/
    ├── models/{finance,user}.py     # Django ORM ({Concept}Model)
    ├── migrations/         # HAND-WRITTEN (see docs/adr/002)
    ├── templates/          # Server-rendered frontend
    └── admin.py, signals.py, views.py

config/                     # Django settings, urls.py (NinjaAPI instance), celery.py
tests/
├── unit/{domain,application,infrastructure}/
├── fakes/repositories.py   # In-memory fakes implementing ALL ABC methods
└── conftest.py
docs/adr/                   # Architecture Decision Records (001–005+)
```

## Dependency rule

```
domain  ←  application  ←  adapters/api  ←  infrastructure
```

- `domain/` imports ONLY: stdlib (`abc`, `typing`, `datetime`, `uuid`, `decimal`, `enum`) + `pydantic`. Never `django`, `celery`, or any framework.
- `application/` imports only from `domain/` (+ stdlib/pydantic).
- `adapters/api/` imports from `application/` and `domain/`; gets use cases via `infrastructure/di.py` factories only.
- `infrastructure/` may import from any layer. Only layer touching `django.db`, `celery`, external APIs.
- `tests/unit/domain` and `tests/unit/application` must not import from `infrastructure/` — use `tests/fakes/repositories.py`.

## Naming conventions

| Artifact | Pattern | Example / Location |
|---|---|---|
| Entity | `{Concept}` frozen Pydantic | `Account` in `domain/entities/finance.py` |
| Repository interface | `{Concept}Repository(ABC)` | `domain/repositories/finance.py` |
| Domain exception | `{Concept}{Reason}Error` | `domain/exceptions/finance.py` |
| Use case | `{Verb}{Concept}UseCase`, method `execute()` | `application/use_cases/finance/register_expense.py` |
| DTO | `{Verb}{Concept}Command` / `{Concept}Response` | `application/dtos/finance.py` |
| ORM model | `{Concept}Model` | `infrastructure/django_app/models/finance.py` |
| Repository impl | `Django{Concept}Repository` | `infrastructure/repositories/finance.py` |
| API schema | `{Concept}Request` / `{Concept}Response` (ninja.Schema) | `adapters/api/finance/schemas.py` |
| DI factory | `get_{verb}_{concept}_use_case()` | `infrastructure/di.py` |
| Test file | `test_{feature}.py` | `tests/unit/{layer}/` |

## Key patterns

- Entities are `frozen=True`; state transitions via `entity.model_copy(update={...})` (docs/adr/004).
- Repositories convert ORM → entity before returning. Never leak `{Concept}Model` across layers.
- Domain never raises generic `Exception` — always a typed exception from `domain/exceptions/`.
- Migrations are written by hand, never `makemigrations` (docs/adr/002).
- Auth: Django session; `request.session.get("user_id")` returns a UUID string.
- When a repository ABC changes, update BOTH the Django impl AND `tests/fakes/repositories.py`.

## Commands

```bash
.venv/bin/pytest tests/unit/ -q            # unit tests (no DB)
.venv/bin/pytest -q                        # all tests (needs docker compose up db redis -d)
.venv/bin/ruff check . --fix && .venv/bin/ruff format .
.venv/bin/mypy .
.venv/bin/python manage.py migrate         # never run automatically — user reviews first
```
