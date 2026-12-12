from decimal import Decimal

from django.db import migrations


def normalize(value):
    return " ".join((value or "").strip().casefold().split())


def backfill_budget_items(apps, schema_editor):
    TransactionModel = apps.get_model("life_admin", "TransactionModel")
    PlannedItemModel = apps.get_model("life_admin", "PlannedItemModel")

    transactions = TransactionModel.objects.filter(
        budget_plan_id__isnull=False,
        type__in=["expense", "savings"],
    ).order_by("created_at")
    for transaction in transactions.iterator():
        note = transaction.notes or transaction.description
        existing = PlannedItemModel.objects.filter(
            plan_id=transaction.budget_plan_id,
            category_id=transaction.category_id,
            notes__iexact=note,
        ).first()
        if existing is not None:
            continue

        # If the old transaction had no note and there is exactly one
        # category item, it can already be attributed safely.
        category_items = PlannedItemModel.objects.filter(
            plan_id=transaction.budget_plan_id,
            category_id=transaction.category_id,
        )
        if not note and category_items.count() == 1:
            continue

        PlannedItemModel.objects.create(
            plan_id=transaction.budget_plan_id,
            category_id=transaction.category_id,
            savings_goal_id=None,
            planned_amount_usd=Decimal("0"),
            notes=note,
        )


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0024_add_transaction_planned_item")]

    operations = [migrations.RunPython(backfill_budget_items, migrations.RunPython.noop)]
