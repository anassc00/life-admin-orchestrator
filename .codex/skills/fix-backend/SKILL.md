---
name: fix-backend
description: Diagnose and fix a reported Django, Ninja, Celery, Pydantic, repository, or Clean Architecture backend failure.
---

Require an error, failing endpoint/task, or expected-versus-actual behavior. Trace the
root cause across entity/DTO/use case/ABC/repository/view/fake boundaries. Explain the
cause before applying the smallest fix. Preserve dependency direction and typed domain
exceptions. Run targeted tests, then unit tests plus Ruff and MyPy. Do not run migrations
automatically. Report modified files and a manual verification command when useful.
