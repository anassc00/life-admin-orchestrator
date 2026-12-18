from decimal import Decimal

from django.db import migrations


def consolidate_payment_items(apps, schema_editor):
    TransactionModel = apps.get_model("life_admin", "TransactionModel")
    PlannedItemModel = apps.get_model("life_admin", "PlannedItemModel")

    duplicate_items = PlannedItemModel.objects.filter(
        planned_amount_usd=Decimal("0"),
        notes__startswith="Pago presupuestado:",
    )
    for duplicate in duplicate_items.iterator():
        originals = list(
            PlannedItemModel.objects.filter(
                plan_id=duplicate.plan_id,
                category_id=duplicate.category_id,
                planned_amount_usd__gt=Decimal("0"),
                notes__isnull=True,
            ).exclude(pk=duplicate.pk)
        )
        if len(originals) != 1:
            continue

        original = originals[0]
        TransactionModel.objects.filter(planned_item_id=duplicate.id).update(
            planned_item_id=original.id
        )
        TransactionModel.objects.filter(
            budget_plan_id=duplicate.plan_id,
            category_id=duplicate.category_id,
            planned_item_id__isnull=True,
        ).filter(
            notes=duplicate.notes,
        ).update(planned_item_id=original.id)
        TransactionModel.objects.filter(
            budget_plan_id=duplicate.plan_id,
            category_id=duplicate.category_id,
            planned_item_id__isnull=True,
            description=duplicate.notes,
        ).update(planned_item_id=original.id)
        duplicate.delete()


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0027_link_legacy_budget_transactions")]

    operations = [migrations.RunPython(consolidate_payment_items, migrations.RunPython.noop)]
