---
name: test-gen
description: >
  TDD test generator for life-admin-orchestrator. Use when the user requests a new
  feature, use case, entity, or business rule — generates the failing unit test
  (test_*.py) BEFORE any implementation, respecting layer isolation via tests/fakes/.
---

# test-gen

Generate unit tests **before** implementation (RED phase). Rules and paths come from
`docs/architecture.md` — read it first.

## Target location

| Feature type | Test path |
|---|---|
| Entity invariants, frozen transitions, domain exceptions | `tests/unit/domain/test_{concept}_entities.py` |
| Use case orchestration, DTO transformation | `tests/unit/application/test_{verb}_{concept}.py` (or `tests/unit/application/finance/`) |
| Repository impls, ORM sync behavior | `tests/unit/infrastructure/test_{concept}_repository.py` |

## Isolation rules

- Domain/application tests import only from `domain/`, `application/`, stdlib, `pytest`, and `tests/fakes/` — never from `infrastructure/` or `django`.
- Prefer the in-memory fakes in `tests/fakes/repositories.py` over `MagicMock`. If the use case needs a repository method the fake lacks, add it to the fake (and it must exist on the ABC).
- Build entities directly with `{Concept}(...)` — never via ORM.
- Infrastructure tests may use the Django test DB (`pytest-django`).

## Test structure

```python
class TestRegisterExpenseUseCase:
    def setup_method(self):
        self.repo = FakeExpenseRepository()
        self.sut = RegisterExpenseUseCase(expense_repo=self.repo)

    def test_should_register_expense(self):          # ≥1 happy path
        # Arrange / Act / Assert
        ...

    def test_should_raise_when_account_missing(self):  # ≥1 error case
        with pytest.raises(AccountNotFoundError):
            self.sut.execute(command)
```

Requirements: `self.sut` naming, Arrange/Act/Assert, `test_should_*` names,
≥1 happy path + ≥1 typed-domain-exception error case.

## Output

Report the created path and remind:

```
Test file: <path>
Run: .venv/bin/pytest <path> -q   → must FAIL (RED) before implementing.
```
