from decimal import Decimal

from django.db import migrations


def merge_duplicate_items(apps, schema_editor):
    TransactionModel = apps.get_model("life_admin", "TransactionModel")
    PlannedItemModel = apps.get_model("life_admin", "PlannedItemModel")

    duplicates = PlannedItemModel.objects.filter(
        planned_amount_usd=Decimal("0"),
        notes__startswith="Pago presupuestado:",
    )
    for duplicate in duplicates.iterator():
        candidates = list(
            PlannedItemModel.objects.filter(
                plan_id=duplicate.plan_id,
                category_id=duplicate.category_id,
                planned_amount_usd__gt=Decimal("0"),
                notes__isnull=True,
            ).exclude(pk=duplicate.pk)
        )
        if len(candidates) != 1:
            continue

        original = candidates[0]
        TransactionModel.objects.filter(planned_item_id=duplicate.id).update(
            planned_item_id=original.id
        )
        duplicate.delete()


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0025_backfill_budget_items_from_transactions")]

    operations = [migrations.RunPython(merge_duplicate_items, migrations.RunPython.noop)]
