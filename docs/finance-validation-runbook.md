# Finance restructuring validation runbook

Run these checks from the repository root. Do not use the development database for the migration rehearsal.

## Backend

```bash
uv sync --extra dev
uv run python --version       # must be Python 3.12+
uv run ruff check .
uv run pytest
```

If `uv`/Python 3.12 is not available yet, run these dependency-free checks
from the repository root. They do not replace the runtime suite, but they
provide safe continuation evidence before installing the full environment:

```bash
PYTHONPYCACHEPREFIX=/tmp/life_admin_pycache \
  python3 -m compileall -q application domain adapters infrastructure tests/unit
git diff --check
python3 - <<'PY'
from pathlib import Path
import ast

migrations = sorted(Path("infrastructure/django_app/migrations").glob("[0-9][0-9][0-9][0-9]_*.py"))
known = {path.name[:4] for path in migrations}
errors = []
for path in migrations:
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(target, ast.Name) and target.id == "dependencies" for target in node.targets):
            continue
        if not isinstance(node.value, (ast.List, ast.Tuple)):
            continue
        for dependency in node.value.elts:
            if not isinstance(dependency, (ast.List, ast.Tuple)) or len(dependency.elts) < 2:
                continue
            name = dependency.elts[1]
            if isinstance(name, ast.Constant) and isinstance(name.value, str) and name.value[:4] not in known:
                errors.append((path.name, name.value))
print({"migration_count": len(migrations), "dependency_errors": errors})
assert not errors
PY
```

## Disposable SQLite migration rehearsal

```bash
tmpdir=$(mktemp -d)
DATABASE_URL="sqlite:///$tmpdir/finance-rehearsal.sqlite3" \
  uv run python manage.py migrate
DATABASE_URL="sqlite:///$tmpdir/finance-rehearsal.sqlite3" \
  uv run python manage.py audit_finance_legacy --json
rm -rf "$tmpdir"
```

The rehearsal must apply migrations `0001` through `0021` without changing the project development database. The audit output reports each restructuring migration plus applied and pending counts. It also reports savings records without a linked ledger transaction; review those against the legacy amount/date matching performed by migration `0017`. Migration `0017` rebuilds materialized account balances from the transaction ledger, `0018` removes the implicit budget amount default, `0019` stores market-rate fetch status/error metadata, `0020` enforces VES/USD/USDT and removes the obsolete manual-rate field, and `0021` adds the budget funding lookup index. Migration `0020` stops if unsupported currency values need review.

## Frontend

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm exec tsc --noEmit
pnpm exec expo config --type public
pnpm exec expo start --web
```

If `pnpm install --frozen-lockfile` reports that `expo-notifications` is missing from
the lockfile, run `pnpm install` once, review the lockfile diff, and commit the
resulting dependency resolution. Do not hand-edit the lockfile.

For push tokens, configure the EAS project identifier in the Expo app configuration
or through the EAS project linkage before building. The backend cannot register a
usable Expo token without that project context.

For native push testing, use an Expo development build. Expo Go on Android does not provide remote push functionality for current SDK versions. Verify permission denial, token registration, token deactivation, and receipt of the month-end VES review notification. Follow the detailed checklist in `docs/native-push-validation.md`.

## Required evidence to record

- Python version and test/Ruff output.
- Migration list showing `0001`–`0021` applied in the disposable database.
- `audit_finance_legacy --json` output.
- TypeScript and Expo config output.
- A manual push test result for iOS/Android development builds.
- The EAS project identifier and the reviewed `pnpm-lock.yaml` dependency diff.
