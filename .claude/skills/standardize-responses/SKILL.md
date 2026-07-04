---
name: standardize-responses
description: >
  Standardize HTTP responses and error handling in the life-admin-orchestrator Django
  Ninja API. Use when the user asks to format errors, unify JSON payloads, or handle
  global exceptions. Creates shared schemas + exception handlers in adapters/api/shared/.
---

# standardize-responses

Unify success and error payloads for the API defined in `config/urls.py` (`NinjaAPI` instance).
Shared code goes in `adapters/api/shared/`.

## Target shapes

```json
// success                                  // error
{"status_code": 200,                        {"status_code": 404,
 "message": "OK",                            "error": "Not Found",
 "data": { ... }}                            "message": ["<detail>"],
                                             "timestamp": "<iso8601>",
                                             "path": "/api/finance/..."}
```

## Steps

1. **Schemas** — `adapters/api/shared/schemas.py`:
   `ApiSuccessResponse(Schema, Generic[T])` with `status_code/message/data`, and
   `ApiErrorResponse(Schema)` with `status_code/error/message/timestamp/path` plus a
   `build()` classmethod that stamps `datetime.now(timezone.utc)`.
2. **Handlers** — `adapters/api/shared/exception_handlers.py` with
   `register_exception_handlers(api: NinjaAPI)`:
   - Pydantic `ValidationError` → 422 with `exc.errors()` messages
   - Domain exceptions from `domain/exceptions/{finance,user}.py`:
     `*NotFoundError` → 404, `Duplicate*` → 409, business-rule violations → 422.
     Read the actual exception classes before mapping — do not invent names.
   - Catch-all `Exception` → 500: `logger.exception(...)` server-side, generic message to client.
3. **Register** — call `register_exception_handlers(api)` in `config/urls.py` right after the
   `NinjaAPI(...)` instantiation.
4. **Apply to endpoints** — in `adapters/api/{finance,users}/views.py`, set
   `response={<code>: ApiSuccessResponse[XResponse]}` on routes and wrap results.
   Remove per-view try/except blocks that the global handlers now cover.

## Validation

```bash
.venv/bin/mypy adapters/ config/ && .venv/bin/ruff check . --fix
.venv/bin/pytest tests/unit/ -q
```
Confirm Swagger (`/api/docs`) still renders and update `docs/api.md` if response shapes changed.
Handlers may import domain exceptions, but must never leak stack traces or internals to clients.
