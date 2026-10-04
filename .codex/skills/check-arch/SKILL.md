---
name: check-arch
description: Validate a proposed or changed module against this project's Clean Architecture placement, naming, and dependency rules.
---

Read `.codex/context.md` and `docs/architecture.md` first. Inspect the affected files
and imports. Check placement, naming, inward-only dependencies, DI usage in API views,
and the LangGraph exception described in the context file. Do not edit files.

Return:

```text
check-arch: PASS | FAIL
Placement    : OK | issue and expected path
Naming       : OK | issue and expected name
Dependencies : OK | file:line evidence
```

On failure, stop implementation and state the smallest corrective move.
