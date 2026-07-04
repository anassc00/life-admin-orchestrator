---
name: check-arch
description: >
  Architecture sentinel for Clean Architecture compliance in life-admin-orchestrator.
  Use when creating a new module, folder, use case, entity, repository, or endpoint;
  when an import may cross layers; or when the user asks where code belongs.
  Validates structure, naming, and the dependency rule against docs/architecture.md.
---

# check-arch

Validate proposed or existing code against `docs/architecture.md` (single source of truth).
Read that document first — do not rely on memorized rules.

## Checks

1. **Placement** — the artifact lives in the correct layer path:
   - Entities → `domain/entities/`, exceptions → `domain/exceptions/`, repo ABCs → `domain/repositories/`
   - Use cases → `application/use_cases/{finance,users}/<verb_concept>.py` (one file per use case), DTOs → `application/dtos/`
   - Endpoints/schemas → `adapters/api/{module}/views.py` + `schemas.py`
   - ORM models, repo impls, Celery tasks, DI → `infrastructure/`
2. **Naming** — matches the conventions table in `docs/architecture.md` (`{Verb}{Concept}UseCase`, `Django{Concept}Repository`, `{Concept}Model`, etc.).
3. **Dependency rule** — delegate to the `arch-reviewer` agent on the affected files.
   The agent returns a `PASS` or `FAIL` verdict with file:line evidence.
4. **Cross-cutting concerns** (auth, config, logging) live in `infrastructure/` or `config/` only — no domain/application representation.

## Report

```
check-arch: PASS | FAIL
Placement    : OK | <issue + correct path>
Naming       : OK | <issue + correct name>
Dependencies : <arch-reviewer verdict>
```

On FAIL: stop any code generation, explain the violation citing `docs/architecture.md`, and propose the fix. On PASS: proceed.
