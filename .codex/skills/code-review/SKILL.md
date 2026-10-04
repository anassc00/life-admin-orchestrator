---
name: code-review
description: Review pending life-admin-orchestrator changes for semantic architecture and persistence mistakes before committing.
---

Read every changed file, plus `.codex/context.md` and `docs/architecture.md`. Review
the working and staged diffs. Check frozen entities, ORM-to-entity conversion, ABC/fake/
implementation parity, typed exceptions, hand-written migrations, DI factories, and
authenticated ownership guards on finance operations.

Return only real findings with `file:line`, rule, and a concrete fix. If clean, return
`code-review: PASS` and suggest `$commit-pro`.
