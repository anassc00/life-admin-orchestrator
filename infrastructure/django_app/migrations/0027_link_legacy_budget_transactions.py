from decimal import Decimal

from django.db import migrations


def normalize(value):
    return " ".join((value or "").strip().casefold().split())


def legacy_note(transaction):
    value = transaction.notes or transaction.description or ""
    prefix = "pago presupuestado:"
    if value.casefold().startswith(prefix):
        return ""
    return value


def link_legacy_transactions(apps, schema_editor):
    TransactionModel = apps.get_model("life_admin", "TransactionModel")
    PlannedItemModel = apps.get_model("life_admin", "PlannedItemModel")

    transactions = TransactionModel.objects.filter(
        budget_plan_id__isnull=False,
        planned_item_id__isnull=True,
        type__in=["expense", "savings"],
    ).order_by("created_at")
    for transaction in transactions.iterator():
        candidates = list(
            PlannedItemModel.objects.filter(
                plan_id=transaction.budget_plan_id,
                category_id=transaction.category_id,
            )
        )
        if not candidates:
            continue

        note = normalize(legacy_note(transaction))
        exact = [item for item in candidates if normalize(item.notes) == note]
        if len(exact) == 1:
            transaction.planned_item_id = exact[0].id
            transaction.save(update_fields=["planned_item_id"])
            continue

        # Older payments used "Pago presupuestado: <category>" and had no
        # note. If only one planned row exists for that category, it is safe
        # to restore the link.
        without_note = [item for item in candidates if not normalize(item.notes)]
        if not note and len(without_note) == 1:
            transaction.planned_item_id = without_note[0].id
            transaction.save(update_fields=["planned_item_id"])
            continue

        amount_usd = transaction.amount_usd
        if amount_usd is None:
            amount_usd = transaction.amount / (transaction.exchange_rate or Decimal("1"))
        amount_matches = [item for item in candidates if item.planned_amount_usd == amount_usd]
        if len(amount_matches) == 1:
            transaction.planned_item_id = amount_matches[0].id
            transaction.save(update_fields=["planned_item_id"])


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0026_merge_duplicate_legacy_budget_items")]

    operations = [migrations.RunPython(link_legacy_transactions, migrations.RunPython.noop)]
