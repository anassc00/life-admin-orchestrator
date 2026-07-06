"""
Management command: purge_test_users
BL6 — Delete every user except the target account and cascade all their data.

Usage:
    # Dry run (default — shows what would be deleted, touches nothing)
    uv run python manage.py purge_test_users

    # Dry run keeping a different email
    uv run python manage.py purge_test_users --keep other@example.com

    # Actually delete (wraps everything in a transaction; rolls back on any error)
    uv run python manage.py purge_test_users --confirm
"""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import connection, transaction

# Deletion order: leaf tables first, then their parents, users last.
# Tables marked with a "via" comment use a subquery because they don't have
# a direct user_id column.
_STEPS: list[dict] = [
    # ── Auth ──────────────────────────────────────────────────────────────────
    {
        "table": "api_tokens",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "API tokens",
    },
    {
        "table": "password_reset_tokens",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "password reset tokens",
    },
    # ── Notifications (BL1) ───────────────────────────────────────────────────
    {
        "table": "notifications",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "notifications",
    },
    # ── Finance snapshots & rates ─────────────────────────────────────────────
    {
        "table": "monthly_snapshots",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "monthly snapshots",
    },
    {
        "table": "user_exchange_rates",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "user exchange rates",
    },
    # ── Budget ────────────────────────────────────────────────────────────────
    {
        "table": "planned_items",
        "clause": (
            "plan_id IN ("
            "  SELECT id FROM budget_plans"
            "  WHERE user_id IN (SELECT id FROM users WHERE email <> %s)"
            ")"
        ),
        "label": "planned budget items",
    },
    {
        "table": "budget_plans",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "budget plans",
    },
    # ── Savings distribution ──────────────────────────────────────────────────
    {
        "table": "savings_distribution_items",
        "clause": (
            "plan_id IN ("
            "  SELECT id FROM savings_distribution_plans"
            "  WHERE user_id IN (SELECT id FROM users WHERE email <> %s)"
            ")"
        ),
        "label": "savings distribution items",
    },
    {
        "table": "savings_distribution_plans",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "savings distribution plans",
    },
    # ── Savings ───────────────────────────────────────────────────────────────
    {
        "table": "savings_deposits",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "savings deposits",
    },
    {
        "table": "savings_goals",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "savings goals",
    },
    # ── Debts (BL2) ───────────────────────────────────────────────────────────
    {
        "table": "debt_payments",
        "clause": (
            "debt_id IN ("
            "  SELECT id FROM debts"
            "  WHERE user_id IN (SELECT id FROM users WHERE email <> %s)"
            ")"
        ),
        "label": "debt payments",
    },
    {
        "table": "debts",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "debts",
    },
    # ── Finance core ──────────────────────────────────────────────────────────
    {
        "table": "expenses",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "expenses",
    },
    {
        "table": "invoices",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "invoices",
    },
    {
        "table": "recurring_transactions",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "recurring transactions",
    },
    {
        "table": "transactions",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "transactions",
    },
    {
        "table": "expense_categories",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "expense categories",
    },
    {
        "table": "accounts",
        "clause": "user_id IN (SELECT id FROM users WHERE email <> %s)",
        "label": "accounts",
    },
    # ── Users (last) ──────────────────────────────────────────────────────────
    {
        "table": "users",
        "clause": "email <> %s",
        "label": "users",
    },
]


def _count(cursor, table: str, clause: str, email: str) -> int:
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {clause}", [email])  # noqa: S608
    return cursor.fetchone()[0]


class Command(BaseCommand):
    help = (
        "Delete all users except --keep <email> and cascade all their finance data. "
        "Runs as a dry run by default. Pass --confirm to execute."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--keep",
            default="anasantossofiacerp@gmail.com",
            metavar="EMAIL",
            help="Email of the account to preserve (default: anasantossofiacerp@gmail.com)",
        )
        parser.add_argument(
            "--confirm",
            action="store_true",
            default=False,
            help="Actually delete. Without this flag the command only prints what would be removed.",
        )

    def handle(self, *args, **options):
        keep_email: str = options["keep"]
        confirmed: bool = options["confirm"]

        self.stdout.write(self.style.WARNING(f"\nKeeping: {keep_email}"))
        self.stdout.write("=" * 60)

        # ── Verify target user exists ─────────────────────────────────────────
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, email FROM users WHERE email = %s", [keep_email])
            target = cursor.fetchone()

        if not target:
            self.stderr.write(
                self.style.ERROR(f"ERROR: user '{keep_email}' not found in the database.")
            )
            return

        self.stdout.write(f"Target user ID: {target[0]}")

        # ── Count what would be deleted ───────────────────────────────────────
        self.stdout.write("\nRows to delete (dry run):")
        total = 0
        with connection.cursor() as cursor:
            for step in _STEPS:
                n = _count(cursor, step["table"], step["clause"], keep_email)
                total += n
                marker = "  " if n == 0 else "  [!]"
                self.stdout.write(f"{marker} {step['label']}: {n}")

        self.stdout.write(f"\nTotal rows: {total}")

        if not confirmed:
            self.stdout.write(
                self.style.WARNING(
                    "\nDRY RUN — nothing was deleted. " "Re-run with --confirm to execute."
                )
            )
            return

        # ── Execute inside a transaction ──────────────────────────────────────
        self.stdout.write(self.style.WARNING("\nExecuting inside a transaction…"))
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    deleted_totals: dict[str, int] = {}
                    for step in _STEPS:
                        cursor.execute(
                            f"DELETE FROM {step['table']} WHERE {step['clause']}",  # noqa: S608
                            [keep_email],
                        )
                        deleted_totals[step["label"]] = cursor.rowcount

                    # Verify exactly one user remains
                    cursor.execute("SELECT COUNT(*) FROM users")
                    remaining = cursor.fetchone()[0]
                    if remaining != 1:
                        raise RuntimeError(
                            f"Expected 1 user after cleanup, found {remaining}. Rolling back."
                        )

        except Exception as exc:
            self.stderr.write(self.style.ERROR(f"\nROLLED BACK — {exc}"))
            raise SystemExit(1) from exc

        # ── Summary ───────────────────────────────────────────────────────────
        self.stdout.write(self.style.SUCCESS("\nDone. Rows deleted:"))
        for label, n in deleted_totals.items():
            if n:
                self.stdout.write(f"  {label}: {n}")

        self.stdout.write(
            self.style.SUCCESS(f"\nDatabase now contains exactly 1 user: {keep_email}")
        )
        self.stdout.write(
            "Next step: run audit queries from PENDING_TASK.md (Phase 3) "
            "to clean up any dummy data belonging to the target user."
        )
