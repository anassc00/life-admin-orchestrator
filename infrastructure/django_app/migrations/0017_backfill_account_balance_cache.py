from decimal import Decimal

from django.db import migrations

INCOME_TYPES = {"income", "exchange_in", "savings_withdrawal"}
OUTGOING_TYPES = {"expense", "exchange_out", "savings"}


def backfill_account_balance_cache(apps, schema_editor):
    account_model = apps.get_model("life_admin", "AccountModel")
    transaction_model = apps.get_model("life_admin", "TransactionModel")
    savings_deposit_model = apps.get_model("life_admin", "SavingsDepositModel")

    for account in account_model.objects.all().iterator():
        supported = [str(currency).upper() for currency in (account.supported_currencies or [])]
        cache: dict[str, str] = {}
        for currency in supported:
            balance = Decimal("0")
            rows = list(
                transaction_model.objects.filter(account_id=account.id, currency=currency).values(
                    "id", "type", "amount", "date", "notes", "savings_entry_id"
                )
            )
            for row in rows:
                if row["type"] in INCOME_TYPES:
                    balance += row["amount"]
                elif row["type"] in OUTGOING_TYPES:
                    balance -= row["amount"]

            # Older savings records could exist without the corresponding
            # ledger transaction. Include those records once so the cache
            # reflects the money that was actually set aside. Newer savings
            # transactions are linked through savings_entry_id and are
            # already included above, so they are skipped here.
            linked_savings_ids = {
                row["savings_entry_id"]
                for row in rows
                if row["savings_entry_id"] is not None
            }
            unmatched_legacy_transactions = [
                row
                for row in rows
                if row["type"] == "savings" and row["savings_entry_id"] is None
            ]
            legacy_savings = savings_deposit_model.objects.filter(
                account_id=account.id,
                currency=currency,
            )
            for deposit in legacy_savings.iterator():
                if deposit.id in linked_savings_ids:
                    continue
                # Before savings_entry_id existed, the application still
                # wrote a SAVINGS transaction. Match that historical pair so
                # it is not subtracted twice. Consume one candidate per
                # deposit to handle repeated amounts on different dates.
                matched_index = next(
                    (
                        index
                        for index, row in enumerate(unmatched_legacy_transactions)
                        if row["amount"] == deposit.amount
                        and row["date"] == deposit.date
                    ),
                    None,
                )
                if matched_index is not None:
                    unmatched_legacy_transactions.pop(matched_index)
                    continue
                if getattr(deposit, "entry_type", "contribution") == "withdrawal":
                    balance += deposit.amount
                else:
                    balance -= deposit.amount
            cache[currency] = str(balance.quantize(Decimal("0.01")))
        account_model.objects.filter(pk=account.pk).update(balance_cache=cache)


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0016_backfill_usd_snapshots")]

    operations = [
        migrations.RunPython(backfill_account_balance_cache, migrations.RunPython.noop),
    ]
