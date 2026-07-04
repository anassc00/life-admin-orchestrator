---
name: feature-plan
description: >
  Feature planning and ideation for life-admin-orchestrator, BEFORE any implementation.
  Use when the user has a vague or new feature idea, wants to explore an approach,
  asks "how would we build X", or needs design decisions documented. Produces per-layer
  impact analysis, an ADR in docs/adr/, and a task list ready for /new-feature.
---

# feature-plan

Turn a vague idea into an implementable plan. **No implementation code in this skill.**
Structure and conventions come from `docs/architecture.md`.

## Process

### 1. Understand the idea
Ask only what's missing: the problem it solves, target module (`finance`, `users`, new),
and any constraint (multi-currency, offline, external API). Explore the existing code
(entities, use cases, endpoints) to ground the plan in what already exists.

### 2. Impact analysis per layer
Produce a table covering only the layers actually affected:

| Layer | Changes |
|---|---|
| `domain/` | new/changed entities, exceptions, repository ABC methods |
| `application/` | new use case files (`use_cases/<module>/<verb_concept>.py`), DTOs, agent changes |
| `adapters/api/` | new/changed endpoints in `views.py` + `schemas.py` |
| `infrastructure/` | ORM models, hand-written migration, repo impls, DI factories, Celery tasks |
| `tests/` | unit tests per layer + `tests/fakes/repositories.py` updates |

Flag risks: breaking API changes, migration on large tables, dependency-rule pressure.

### 3. Design decisions → ADR
For each non-obvious decision (data model shape, external API choice, sync vs Celery,
caching), present options with trade-offs, agree with the user, then write
`docs/adr/NNN-<slug>.md` (next number after the existing ones) using the format of
`docs/adr/001-clean-architecture.md`: Status / Context / Decision / Consequences.

### 4. Task list
Emit ordered, implementable tasks with IDs, innermost layer first:

```
FP1 — domain: <entity/exception/ABC change>
FP2 — application: <use case + DTO>
FP3 — infrastructure: <model + migration + repo impl + DI>
FP4 — adapters: <endpoint + schema>
FP5 — tests/docs: <fakes, docs/api.md>
```

Close with: "Plan ready — run `/new-feature` to implement, starting with FP1."
