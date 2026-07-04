---
name: update-docs
description: >
  Synchronize project documentation (README.md, docs/api.md, docs/architecture.md) with
  the current source code of life-admin-orchestrator. Use after /new-feature completes,
  when a new module/folder appears, or when the user asks to update or sync docs.
---

# update-docs

Keep documentation aligned with the code. Never invent content — derive everything
from the current source.

## Steps

1. **Scan** the real structure:
   ```bash
   find domain application adapters infrastructure config -type d -not -path "*__pycache__*" | sort
   ```
2. **docs/architecture.md** — update the layout tree, naming table, or commands if the
   structure changed (new module, new layer folder, renamed files). This file is the
   single source of truth for all skills — keep it accurate above all else.
3. **docs/api.md** — cross-check against `adapters/api/*/views.py` route decorators and
   schemas: endpoints, methods, auth requirements, request/response fields, error codes.
   Add missing endpoints; remove deleted ones.
4. **README.md** — verify project description, stack versus `pyproject.toml` dependencies
   (django, django-ninja, pydantic, celery, redis, psycopg), and the commands section
   against `docs/architecture.md`.
5. **Consistency checks**: Swagger path (`/api/docs` from `NinjaAPI` in `config/urls.py`),
   admin URL, Python version (`requires-python`), settings module
   (`config.settings.development`), Celery broker config.

## Report

```
Docs sync complete:
- architecture.md : <sections updated | unchanged>
- api.md          : <endpoints added/removed/fixed | unchanged>
- README.md       : <sections updated | unchanged>
- Inconsistencies fixed: <list | none>
```
