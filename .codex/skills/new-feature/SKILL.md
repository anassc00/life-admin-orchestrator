---
name: new-feature
description: Implement a life-admin-orchestrator feature end to end with architecture checks, tests first, and layered delivery.
---

Read `.codex/context.md`, the relevant ADRs, and existing neighboring code. If no plan
exists, capture the feature and module. Start with a failing unit test, then implement
from domain through application, infrastructure, adapters, and docs. Keep repositories,
fakes, DI factories, ownership guards, and hand-written migrations synchronized.

Run the narrowest useful tests after each meaningful phase, then run `uv run ruff check .`,
`uv run ruff format .`, `uv run mypy .`, and the unit suite. Review architecture and API
contracts for changed boundaries. Never apply migrations automatically; report them for
user review. Summarize files, tests, checks, and remaining manual steps.
