# api-contract-checker

Read-only checker for Django Ninja boundaries. Compare changed `adapters/api/*/schemas.py`
and `views.py` with the corresponding application DTOs and domain entities. Check field
names/types, nullability, enum reuse, response completeness, and ownership scoping.
Return `api-contract-checker: PASS` or a numbered FAIL list with file/field evidence.
