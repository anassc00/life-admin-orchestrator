---
name: new-feature
description: >
  Full-cycle TDD feature orchestrator for life-admin-orchestrator. Use when the user
  wants to create a new feature, implement a requirement, or build a new use case
  end-to-end. Runs Red-Green-Refactor coordinating /check-arch and /test-gen.
---

# new-feature

TDD pipeline (RED → GREEN → REFACTOR). Shared rules live in `docs/architecture.md`;
architecture validation and test generation are delegated to `/check-arch` and
`/test-gen` — do not re-declare their rules here.

## Pipeline

### 1. Capture requirements
Ask (and wait for answers): feature description, and target module (`finance`, `users`, or new).
If a plan already exists from `/feature-plan`, use it and skip questions already answered.

### 2. Validate architecture — delegate to `/check-arch`
Run the `/check-arch` skill on the proposed files/placement.
**Gate:** any violation stops the pipeline until fixed.

### 3. RED — delegate to `/test-gen`
Run the `/test-gen` skill to create the failing test, then verify:
```bash
.venv/bin/pytest <test_path> -q
```
**Gate:** tests MUST fail. If they pass, fix the test before continuing.

### 4. GREEN — implement
Write the minimum code to pass, in dependency order
(entity/exception → repository ABC → use case + DTO → DI factory → repo impl/model → endpoint + schema),
following the naming table and patterns in `docs/architecture.md`.
Remember: update `tests/fakes/repositories.py` if a repository ABC changed.

Re-run the test until green:
```bash
.venv/bin/pytest <test_path> -q
```
**Gate:** do not advance with failing tests.

### 5. REFACTOR — verify
```bash
.venv/bin/ruff check . --fix && .venv/bin/ruff format .
.venv/bin/mypy .
.venv/bin/pytest tests/unit/ -q     # full unit suite, no regressions
```
If an ORM model changed: write the migration **by hand** in
`infrastructure/django_app/migrations/` (docs/adr/002) and let the user review/apply it —
never run `migrate` automatically.

### 6. Summary
Report: feature, module, test file, implementation files, test count, lint/type status,
and pending manual steps (migration review, `/update-changelog`).
