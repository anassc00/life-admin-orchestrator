---
name: code-review
description: >
  Semantic pre-commit review for life-admin-orchestrator. Use before committing, when
  the user asks to review changes, or after implementing a feature. Checks the
  project-specific rules that /check-arch (structural) does not cover: frozen entities,
  ORM→entity conversion, fakes in sync with ABCs.
---

# code-review

Review the pending diff (`git diff` + `git diff --cached`) against the semantic rules
below. Read each changed file — do not judge from the diff alone. Complements
`/check-arch` (structure); reference: `docs/architecture.md`.

## Checks

1. **Frozen entities** — every Pydantic entity in `domain/entities/` keeps
   `frozen=True`; no code mutates an entity attribute directly (must use
   `model_copy(update={...})`).
2. **ORM→entity conversion** — repository methods in `infrastructure/repositories/`
   return domain entities, never `{Concept}Model` instances; querysets are converted
   before crossing the boundary.
3. **Fakes in sync** — if a repository ABC in `domain/repositories/` gained/changed a
   method, both the `Django{Concept}Repository` impl AND `tests/fakes/repositories.py`
   implement it with the same signature.
4. **Typed exceptions** — new failure paths raise typed exceptions from
   `domain/exceptions/`, not generic `Exception`; new exceptions follow
   `{Concept}{Reason}Error`.
5. **Migration accompanies model change** — any edit in `django_app/models/` comes with
   a hand-written migration in `django_app/migrations/` (never `makemigrations`).
6. **DI wiring** — new use cases have a `get_<x>_use_case()` factory in
   `infrastructure/di.py`, and views obtain them only through it.
7. **Ownership guard** — new finance endpoints/use cases scope queries by the
   authenticated `user_id` (no cross-user data access).

## Report

```
code-review: PASS | N issue(s)
1. <file>:<line> — <rule violated> — <suggested fix>
...
```

Only report real violations with file:line evidence. If PASS, say so and suggest
`/commit-pro`.
