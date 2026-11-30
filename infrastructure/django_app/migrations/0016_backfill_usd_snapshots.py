from django.db import migrations


def backfill_usd_snapshots(apps, schema_editor):
    transaction_model = apps.get_model("life_admin", "TransactionModel")
    savings_deposit_model = apps.get_model("life_admin", "SavingsDepositModel")

    for transaction in transaction_model.objects.filter(amount_usd__isnull=True).iterator():
        currency = (transaction.currency or "").upper()
        if currency in {"USD", "USDT"}:
            transaction.amount_usd = transaction.amount
            transaction.conversion_source = "fixed_parity"
        elif currency == "VES" and transaction.exchange_rate and transaction.exchange_rate > 0:
            # Legacy records used exchange_rate as VES per USD. Preserve the
            # historical quote without claiming a current BCV observation.
            transaction.amount_usd = transaction.amount / transaction.exchange_rate
            transaction.conversion_source = "legacy_exchange_rate"
        else:
            continue
        transaction.save(update_fields=["amount_usd", "conversion_source"])

    for deposit in savings_deposit_model.objects.filter(amount_usd__isnull=True).iterator():
        currency = (deposit.currency or "").upper()
        if currency not in {"USD", "USDT"}:
            continue
        deposit.amount_usd = deposit.amount
        deposit.conversion_source = "fixed_parity"
        deposit.save(update_fields=["amount_usd", "conversion_source"])


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0015_add_push_tokens")]

    operations = [migrations.RunPython(backfill_usd_snapshots, migrations.RunPython.noop)]
