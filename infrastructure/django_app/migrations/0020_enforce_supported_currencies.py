from django.db import migrations, models
from django.db.models import Q

SUPPORTED_CURRENCIES = ("VES", "USD", "USDT")


def reject_unsupported_currencies(apps, schema_editor):
    """Require explicit cleanup before constraining existing finance data."""
    database = schema_editor.connection.alias
    models_to_check = (
        "TransactionModel",
        "SavingsDepositModel",
        "ExpenseModel",
        "InvoiceModel",
        "RecurringTransactionModel",
        "DebtModel",
    )
    invalid = {}
    for model_name in models_to_check:
        model = apps.get_model("life_admin", model_name)
        values = (
            model.objects.using(database)
            .exclude(currency__in=SUPPORTED_CURRENCIES)
            .values_list("currency", flat=True)
            .distinct()
        )
        unsupported = sorted(str(value) for value in values)
        if unsupported:
            invalid[model._meta.db_table] = unsupported

    exchange_rate_model = apps.get_model("life_admin", "UserExchangeRateModel")
    old_manual_rates = (
        exchange_rate_model.objects.using(database).filter(usd_mxn__isnull=False).count()
    )
    if old_manual_rates:
        invalid["user_exchange_rates.manual_currency_rates"] = [
            f"{old_manual_rates} non-empty records"
        ]

    account_model = apps.get_model("life_admin", "AccountModel")
    for account_id, supported, defaults, balances in account_model.objects.using(
        database
    ).values_list("id", "supported_currencies", "default_currencies", "balance_cache"):
        invalid_values = set(supported or ()) | set(defaults or ()) | set((balances or {}).keys())
        invalid_values -= set(SUPPORTED_CURRENCIES)
        if invalid_values:
            invalid.setdefault("accounts", []).append(
                f"{account_id}: {', '.join(sorted(map(str, invalid_values)))}"
            )

    if invalid:
        details = "; ".join(
            f"{table}: {', '.join(values)}" for table, values in sorted(invalid.items())
        )
        raise RuntimeError(
            "Unsupported currency values exist. Review and resolve these records before "
            f"retrying this migration: {details}"
        )


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0019_add_market_rate_status")]

    operations = [
        migrations.RunPython(reject_unsupported_currencies, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="invoicemodel",
            name="currency",
            field=models.CharField(default="VES", max_length=3),
        ),
        migrations.AlterField(
            model_name="expensemodel",
            name="currency",
            field=models.CharField(default="VES", max_length=3),
        ),
        migrations.AddConstraint(
            model_name="transactionmodel",
            constraint=models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="tx_currency_supported",
            ),
        ),
        migrations.AddConstraint(
            model_name="savingsdepositmodel",
            constraint=models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="savings_currency_supported",
            ),
        ),
        migrations.AddConstraint(
            model_name="expensemodel",
            constraint=models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="expense_currency_supported",
            ),
        ),
        migrations.AddConstraint(
            model_name="invoicemodel",
            constraint=models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="invoice_currency_supported",
            ),
        ),
        migrations.AddConstraint(
            model_name="recurringtransactionmodel",
            constraint=models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="recurring_currency_supported",
            ),
        ),
        migrations.AddConstraint(
            model_name="debtmodel",
            constraint=models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="debt_currency_supported",
            ),
        ),
        migrations.RemoveField(model_name="userexchangeratemodel", name="usd_mxn"),
    ]
