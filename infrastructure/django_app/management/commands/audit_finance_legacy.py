"""Report finance records that still need a migration policy."""

import json

from django.core.management.base import BaseCommand
from django.db.migrations.recorder import MigrationRecorder
from django.db.models import Q


class Command(BaseCommand):
    help = "Audit finance snapshot coverage and unsupported currencies without changing data."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json")

    def handle(self, *args, **options):
        from infrastructure.django_app.models.finance import (
            AccountModel,
            BudgetPlanModel,
            ExpenseCategoryModel,
            ExpenseModel,
            InvoiceModel,
            MarketRateModel,
            MonthlySnapshotModel,
            SavingsDepositModel,
            TransactionModel,
            UserExchangeRateModel,
        )

        restructuring_migrations = (
            "0008_add_transaction_conversion_snapshot",
            "0009_add_budget_periods_and_funding",
            "0010_add_transaction_budget_link",
            "0011_add_savings_conversion_snapshot",
            "0012_add_savings_entry_type",
            "0013_link_savings_funded_expenses",
            "0014_add_category_parent",
            "0015_add_push_tokens",
            "0016_backfill_usd_snapshots",
            "0017_backfill_account_balance_cache",
            "0018_require_explicit_budget_amount",
            "0019_add_market_rate_status",
            "0020_enforce_supported_currencies",
            "0021_add_budget_funding_index",
        )
        applied_migrations = set(
            MigrationRecorder.Migration.objects.filter(
                app="life_admin", name__in=restructuring_migrations
            ).values_list("name", flat=True)
        )

        transactions = TransactionModel.objects.all()
        savings = SavingsDepositModel.objects.all()
        linked_savings_ids = transactions.filter(savings_entry_id__isnull=False).values_list(
            "savings_entry_id", flat=True
        )
        report = {
            "migrations": {
                "restructuring": {
                    name: name in applied_migrations for name in restructuring_migrations
                },
                "restructuring_applied": len(applied_migrations),
                "restructuring_pending": len(restructuring_migrations) - len(applied_migrations),
            },
            "transactions": {
                "total": transactions.count(),
                "missing_amount_usd": transactions.filter(amount_usd__isnull=True).count(),
                "ves_missing_rate": transactions.filter(currency="VES", amount_usd__isnull=True)
                .filter(Q(exchange_rate__isnull=True) | Q(exchange_rate__lte=0))
                .count(),
                "unsupported_currency": transactions.exclude(
                    currency__in=["VES", "USD", "USDT"]
                ).count(),
            },
            "savings": {
                "total": savings.count(),
                "missing_amount_usd": savings.filter(amount_usd__isnull=True).count(),
                "ves_unmapped": savings.filter(currency="VES", amount_usd__isnull=True).count(),
                "unsupported_currency": savings.exclude(
                    currency__in=["VES", "USD", "USDT"]
                ).count(),
                "without_linked_ledger_transaction": savings.exclude(
                    id__in=linked_savings_ids
                ).count(),
            },
            "expenses_legacy": {
                "total": ExpenseModel.objects.count(),
                "ves": ExpenseModel.objects.filter(currency="VES").count(),
                "unsupported_currency": ExpenseModel.objects.exclude(
                    currency__in=["VES", "USD", "USDT"]
                ).count(),
            },
            "budgets": {
                "total": BudgetPlanModel.objects.count(),
                "monthly": BudgetPlanModel.objects.filter(period_type="monthly").count(),
                "biweekly": BudgetPlanModel.objects.filter(period_type="biweekly").count(),
                "with_funding_reference": BudgetPlanModel.objects.filter(
                    funding_reference_year__isnull=False,
                    funding_reference_month__isnull=False,
                ).count(),
            },
            "accounts": {
                "total": AccountModel.objects.count(),
                "with_unsupported_currency": sum(
                    1
                    for supported, defaults, balances in AccountModel.objects.values_list(
                        "supported_currencies", "default_currencies", "balance_cache"
                    )
                    if set(supported or ()) - {"VES", "USD", "USDT"}
                    or set(defaults or ()) - {"VES", "USD", "USDT"}
                    or set((balances or {}).keys()) - {"VES", "USD", "USDT"}
                ),
                "without_balance_cache": AccountModel.objects.filter(
                    Q(balance_cache={}) | Q(balance_cache__isnull=True)
                ).count(),
            },
            "invoices": {
                "total": InvoiceModel.objects.count(),
                "unsupported_currency": InvoiceModel.objects.exclude(
                    currency__in=["VES", "USD", "USDT"]
                ).count(),
            },
            "rates": {
                "user_exchange_rates": UserExchangeRateModel.objects.count(),
                "market_rates": MarketRateModel.objects.count(),
            },
            "reports": {
                "monthly_snapshots": MonthlySnapshotModel.objects.count(),
            },
            "categories": {
                "total": ExpenseCategoryModel.objects.count(),
                "top_level": ExpenseCategoryModel.objects.filter(
                    parent_category_id__isnull=True
                ).count(),
            },
        }
        if options["as_json"]:
            self.stdout.write(json.dumps(report, sort_keys=True))
            return
        self.stdout.write("Finance legacy audit")
        for section, values in report.items():
            self.stdout.write(f"{section}: {values}")
