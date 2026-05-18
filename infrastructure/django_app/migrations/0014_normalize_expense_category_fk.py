"""
DB4 — Add expense_category FK to ExpenseModel and backfill existing rows.

The new nullable FK (expense_category_id) links each Expense to its
structured ExpenseCategoryModel when the AI-generated category string
matches a user category by exact name.  Rows that do not match are left
with expense_category_id=NULL; the legacy `category` string is preserved.
"""

from django.db import migrations, models
import django.db.models.deletion


def _backfill_expense_category_fk(apps, schema_editor):
    """Attempt exact-name match of Expense.category → ExpenseCategoryModel."""
    ExpenseModel = apps.get_model("life_admin", "ExpenseModel")
    ExpenseCategoryModel = apps.get_model("life_admin", "ExpenseCategoryModel")

    # Build per-user category lookup: {user_id: {name: id}}
    categories: dict = {}
    for cat in ExpenseCategoryModel.objects.all():
        uid = str(cat.user_id)
        categories.setdefault(uid, {})[cat.name] = cat.id

    updated = 0
    for expense in ExpenseModel.objects.iterator(chunk_size=500):
        uid = str(expense.user_id)
        cat_id = categories.get(uid, {}).get(expense.category)
        if cat_id is not None:
            expense.expense_category_id = cat_id
            expense.save(update_fields=["expense_category_id"])
            updated += 1

    if updated:
        print(f"\n  [0014] Backfilled expense_category_id for {updated} Expense row(s).")


class Migration(migrations.Migration):

    dependencies = [
        ("life_admin", "0013_enforce_user_id_not_null_and_tx_account_user_idx"),
    ]

    operations = [
        # Step 1 — add the new FK column (nullable)
        migrations.AddField(
            model_name="expensemodel",
            name="expense_category",
            field=models.ForeignKey(
                blank=True,
                db_column="expense_category_id",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="expenses",
                to="life_admin.expensecategorymodel",
            ),
        ),

        # Step 2 — backfill existing rows from the legacy category string
        migrations.RunPython(_backfill_expense_category_fk, reverse_code=migrations.RunPython.noop),
    ]
