# life-admin-orchestrator — Codex context

## Purpose

This project is a personal administration system. Its current domains are finance and
users, with an architecture prepared for calendar, documents, and contacts. AI agents
coordinate workflows; they do not own business rules or persistence.

## Runtime shape

```text
HTTP / event / Celery task
          |
          v
adapters/api  ->  application  ->  domain
      |              |             |
      +---------- infrastructure --+
                         |
                   Django/PostgreSQL
```

The dependency direction is inward. `domain` defines entities, typed exceptions, and
repository interfaces. `application` defines DTOs, use cases, and approved agent
orchestration. `adapters` translates HTTP and external payloads. `infrastructure` owns
Django ORM models, concrete repositories, DI, Celery, external clients, and migrations.

## Repository map

- `domain/entities/`: frozen Pydantic entities.
- `domain/exceptions/`: typed business failures.
- `domain/repositories/`: abstract persistence ports and unit-of-work contracts.
- `application/dtos/`: command, query, and response DTOs.
- `application/use_cases/<module>/`: one use case per file, with `execute()`.
- `application/agents/`: LangGraph orchestration that delegates to use cases.
- `adapters/api/<module>/`: Django Ninja views and schemas.
- `infrastructure/repositories/`: ORM-to-entity adapters.
- `infrastructure/django_app/models/`: persistence models.
- `infrastructure/django_app/migrations/`: hand-written migrations.
- `infrastructure/di.py`: use-case factories.
- `tests/fakes/repositories.py`: in-memory implementations of every repository ABC.
- `docs/architecture.md`: structural source of truth for the application architecture.
- `frontend/`: Expo SDK 57 client; its local `AGENTS.md` is authoritative for frontend
  edits.
- Local development uses SQLite by default through `USE_SQLITE=true`; PostgreSQL remains
  the deployment database and an opt-in local alternative.

## Quality commands

```bash
uv run pytest tests/unit/ -q
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy .
```

Use the unit suite for domain/application work. Local development uses SQLite, while
Docker PostgreSQL and Redis are available for full integration or production-like checks.
Do not run `manage.py migrate` as part of ordinary checks.

## Change sequence

For a new feature, work from the inside out: domain entity/exception/port, application
DTO/use case, infrastructure model/repository/DI and hand-written migration, API view
and schema, then tests and documentation. Keep the change small and preserve existing
contracts unless the user explicitly requests a breaking change.

## Known architectural nuance

The project documentation treats LangGraph agent orchestration as an allowed exception
inside `application/agents/`, while the strictest generic dependency checks may flag
all external imports in `application/`. When reviewing an agent, apply the explicit
project convention and call out this discrepancy instead of silently ignoring it.

## UI stabilization decisions (2026-11-28)

- All user-visible copy is Spanish; preserve the app name Life Admin and stable API
  enum values. Presentation labels translate enums separately.
- Registration must not seed financial data. Accounts are user-created with one
  currency each (USD, VES, USDT); the legacy currency arrays carry the same singleton.
- Budget creation asks for available money once; absent detailed funding allocations,
  the manually entered budget is the available funds amount.
- Track device acceptance in `docs/ui-stabilization.md`. Work through its blocks with
  the owner before committing/integrating into main. Do not reset the current local
  user or financial data again as part of routine validation.
