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

### 2. Validate architecture + confirm tests pass baseline — run in parallel
Spawn two agents concurrently:
- **`arch-reviewer`** on the proposed new files/paths to validate the dependency rule.
- **`test-runner`** on `tests/unit/` to confirm the current baseline is green before any changes.

**Gate:** if `arch-reviewer` reports a violation, stop and fix it. If `test-runner` reports
pre-existing failures, surface them to the user before continuing.

### 3. RED — delegate to `/test-gen`
Run the `/test-gen` skill to create the failing test.
Then use **`test-runner`** on the new test file to confirm RED:
- Pass the test file path to `test-runner`; it must return `FAIL`.
- If it returns `PASS`, the test is invalid — fix it before continuing.

### 4. GREEN — implement
Write the minimum code to pass, in dependency order
(entity/exception → repository ABC → use case + DTO → DI factory → repo impl/model → endpoint + schema),
following the naming table and patterns in `docs/architecture.md`.
Remember: update `tests/fakes/repositories.py` if a repository ABC changed.

Use **`test-runner`** on the test file to check GREEN:
**Gate:** do not advance until `test-runner` returns `PASS`.

### 5. REFACTOR — verify
```bash
.venv/bin/ruff check . --fix && .venv/bin/ruff format .
.venv/bin/mypy .
```
Then run two agents concurrently:
- **`arch-reviewer`** on all files touched during implementation.
- **`test-runner`** on `tests/unit/` for regressions.

Both must return `PASS`. If an ORM model changed: write the migration **by hand** in
`infrastructure/django_app/migrations/` (docs/adr/002) and run **`migration-auditor`**
to confirm no drift — let the user review/apply the migration, never run it automatically.

If endpoint schemas changed, run **`api-contract-checker`** on the touched files.

### 6. Summary
Report: feature, module, test file, implementation files, agent verdicts, lint/type status,
and pending manual steps (migration review, `/update-changelog`).
