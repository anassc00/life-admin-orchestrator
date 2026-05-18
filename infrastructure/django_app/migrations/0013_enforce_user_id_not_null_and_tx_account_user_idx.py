"""
DB1 — Enforce NOT NULL on InvoiceModel.user_id and ExpenseModel.user_id.
DB5 — Add composite index (account_id, user_id) on TransactionModel.

The RunPython step audits for orphaned rows (user_id IS NULL) and assigns
a sentinel UUID so the subsequent ALTER COLUMN does not fail.  Any sentinel
rows should be investigated and cleaned up manually after deployment.
"""

import uuid as _uuid

from django.db import migrations, models

_SENTINEL = _uuid.UUID("00000000-0000-0000-0000-000000000001")


def _backfill_null_user_ids(apps, schema_editor):
    """Assign a sentinel UUID to any Invoice/Expense rows that have no user_id.

    A sentinel (all-zeros + last nibble 1) is used instead of deletion so that
    no financial data is silently lost.  These rows should be reviewed and
    reassigned or removed manually after deployment.
    """
    InvoiceModel = apps.get_model("life_admin", "InvoiceModel")
    ExpenseModel = apps.get_model("life_admin", "ExpenseModel")

    orphan_invoices = InvoiceModel.objects.filter(user_id__isnull=True)
    if orphan_invoices.exists():
        count = orphan_invoices.count()
        orphan_invoices.update(user_id=_SENTINEL)
        print(
            f"\n  [0013] WARNING: {count} Invoice row(s) had NULL user_id — "
            f"assigned sentinel {_SENTINEL}.  Review and reassign manually."
        )

    orphan_expenses = ExpenseModel.objects.filter(user_id__isnull=True)
    if orphan_expenses.exists():
        count = orphan_expenses.count()
        orphan_expenses.update(user_id=_SENTINEL)
        print(
            f"\n  [0013] WARNING: {count} Expense row(s) had NULL user_id — "
            f"assigned sentinel {_SENTINEL}.  Review and reassign manually."
        )


class Migration(migrations.Migration):

    dependencies = [
        ("life_admin", "0012_alter_recurringtransactionmodel_id_and_more"),
    ]

    operations = [
        # Step 1 — backfill any NULL user_id values before enforcing NOT NULL
        migrations.RunPython(_backfill_null_user_ids, reverse_code=migrations.RunPython.noop),

        # Step 2 — enforce NOT NULL on InvoiceModel.user_id
        migrations.AlterField(
            model_name="invoicemodel",
            name="user_id",
            field=models.UUIDField(db_index=True),
        ),

        # Step 3 — enforce NOT NULL on ExpenseModel.user_id
        migrations.AlterField(
            model_name="expensemodel",
            name="user_id",
            field=models.UUIDField(db_index=True),
        ),

        # Step 4 — add composite index (account_id, user_id) on TransactionModel (DB5)
        migrations.AddIndex(
            model_name="transactionmodel",
            index=models.Index(fields=["account_id", "user_id"], name="tx_account_user_idx"),
        ),
    ]
