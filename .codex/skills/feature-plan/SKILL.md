---
name: feature-plan
description: Plan a new life-admin-orchestrator feature before implementation, including layer impact, decisions, risks, and an ADR.
---

Clarify only missing requirements, target module, and meaningful constraints. Read the
existing entities, use cases, API, and `.codex/context.md`. Produce an impact table for
domain, application, infrastructure, adapters, tests, and docs. Present options for
non-obvious decisions and wait for the user's choice before recording them. Create the
next numbered ADR under `docs/adr/` using the repository's format, then emit ordered
tasks from innermost layer outward. Do not implement code.

End with: `Plan ready — run $new-feature to implement it.`
