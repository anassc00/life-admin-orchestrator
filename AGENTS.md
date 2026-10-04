# Codex project context

Read `.codex/context.md` before making architectural or cross-layer changes. This
repository is a Django + Django Ninja personal administration system organized as
Clean Architecture.

## Non-negotiable project rules

- Dependencies point inward: `domain` <- `application` <- `adapters` <- `infrastructure`.
- `domain/` is framework-free: only Python standard library, Pydantic, and domain code.
- `application/` uses domain ports and DTOs. Agent orchestration may use LangGraph only
  where the existing architecture explicitly places it.
- API views are thin translators. Obtain use cases through `infrastructure/di.py`.
- Repositories return domain entities, never Django ORM instances.
- Domain entities are frozen Pydantic models; use `model_copy(update={...})` for changes.
- Domain failures use typed exceptions from `domain/exceptions/`.
- Model changes require a hand-written migration. Never run `makemigrations` or apply
  migrations automatically without the user's explicit request.
- Finance reads and writes must be scoped to the authenticated `user_id`.
- Unit tests in `tests/unit/domain` and `tests/unit/application` use fakes and do not
  import infrastructure or Django.
- The frontend is Expo SDK 57. Read `frontend/AGENTS.md` before editing frontend code;
  it requires the exact Expo v57 documentation.

## Codex workflows

Project workflows live under `.codex/skills/`. Use the matching workflow for feature
planning, implementation, architecture checks, backend fixes, reviews, tests, docs,
or commits. Agent role prompts live under `.codex/agents/` and describe focused,
read-only checks that can be delegated when useful.

Before implementation, inspect the relevant existing files and run the narrowest
meaningful tests. For migrations, report the migration for user review rather than
executing it. For commits, inspect the complete diff and ask for confirmation before
creating the commit.
