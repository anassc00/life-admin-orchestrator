from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import (
    Case,
    ExpressionWrapper,
    F,
    Q,
    Sum,
    Value,
    When,
)
from django.db.models import (
    DecimalField as DjDecimalField,
)
from django.db.models.functions import Coalesce

from domain.entities.finance import (
    Account,
    AccountType,
    BudgetFundingAllocation,
    BudgetFundingSource,
    BudgetPlan,
    ConversionSource,
    Currency,
    Debt,
    DebtPayment,
    DebtStatus,
    DebtType,
    Expense,
    ExpenseCategory,
    Frequency,
    IncomeCategory,
    Invoice,
    MarketRate,
    MonthlySnapshot,
    PlannedItem,
    RateSource,
    RecurringTransaction,
    SavingsDeposit,
    SavingsDistributionItem,
    SavingsDistributionPlan,
    SavingsEntryType,
    SavingsGoal,
    SavingsGoalCategory,
    Transaction,
    TransactionType,
    UserExchangeRate,
)
from domain.repositories.finance import (
    AccountRepository,
    BudgetPlanRepository,
    DebtPaymentRepository,
    DebtRepository,
    ExpenseCategoryRepository,
    ExpenseRepository,
    InvoiceRepository,
    MarketRateRepository,
    MonthlySnapshotRepository,
    RecurringTransactionRepository,
    SavingsDepositRepository,
    SavingsDistributionRepository,
    SavingsGoalRepository,
    TransactionRepository,
    UserExchangeRateRepository,
)
from infrastructure.django_app.models.finance import (
    AccountModel,
    BudgetFundingAllocationModel,
    BudgetPlanModel,
    DebtModel,
    DebtPaymentModel,
    ExpenseCategoryModel,
    ExpenseModel,
    InvoiceModel,
    MarketRateModel,
    MonthlySnapshotModel,
    PlannedItemModel,
    RecurringTransactionModel,
    SavingsDepositModel,
    SavingsDistributionItemModel,
    SavingsDistributionPlanModel,
    SavingsGoalModel,
    TransactionModel,
    UserExchangeRateModel,
)


class DjangoAccountRepository(AccountRepository):
    def get_by_id(self, account_id: UUID) -> Account | None:
        try:
            record = AccountModel.objects.get(pk=account_id)
            return self._to_entity(record, self._calculate_current_balance(record))
        except AccountModel.DoesNotExist:
            return None

    def exists_by_name_and_user(self, name: str, user_id: UUID) -> bool:
        return AccountModel.objects.filter(name=name, user_id=user_id).exists()

    def delete(self, account_id: UUID) -> None:
        AccountModel.objects.filter(pk=account_id).delete()

    def save(self, account: Account) -> None:
        _, created = AccountModel.objects.update_or_create(
            pk=account.id,
            defaults={
                "user_id": account.user_id,
                "name": account.name,
                "type": account.type.value,
                "supported_currencies": [c.value for c in account.supported_currencies],
                "default_currencies": [c.value for c in account.default_currencies],
            },
        )
        if created:
            # A1 — initialise cache for new accounts so list_by_user never returns stale data
            cache = {c.value: "0.00" for c in account.supported_currencies}
            AccountModel.objects.filter(pk=account.id).update(balance_cache=cache)

    def list_by_user(self, user_id: UUID) -> list[Account]:
        # A1 — read from pre-computed balance_cache instead of aggregating on every request
        return [
            self._to_entity(record, record.balance_cache or {})
            for record in AccountModel.objects.filter(user_id=user_id)
        ]

    @staticmethod
    def _calculate_current_balance(record: AccountModel) -> dict[str, str]:
        """Calculate an account balance from its ledger for write-time validation.

        The cache is an optimization for listing accounts, but exchange
        validation must not reject a valid operation because that cache was
        stale or missing after an older account/migration.
        """
        balance: dict[str, str] = {}
        for currency in record.supported_currencies:
            transactions = TransactionModel.objects.filter(
                account_id=record.id,
                currency=currency,
            )
            income = transactions.filter(
                type__in=[
                    TransactionType.INCOME.value,
                    TransactionType.EXCHANGE_IN.value,
                    TransactionType.SAVINGS_WITHDRAWAL.value,
                ]
            ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
            expenses = transactions.filter(
                type__in=[
                    TransactionType.EXPENSE.value,
                    TransactionType.EXCHANGE_OUT.value,
                    TransactionType.SAVINGS.value,
                ]
            ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
            balance[currency] = str((income - expenses).quantize(Decimal("0.01")))
        return balance

    @staticmethod
    def _to_entity(record: AccountModel, balance: dict[str, str] | None = None) -> Account:
        return Account(
            id=record.id,
            user_id=record.user_id,
            name=record.name,
            type=AccountType(record.type),
            supported_currencies=[Currency(c) for c in record.supported_currencies],
            default_currencies=[Currency(c) for c in record.default_currencies],
            current_balance=balance or {},
        )


class DjangoTransactionRepository(TransactionRepository):
    def get_by_id(self, transaction_id: UUID) -> Transaction | None:
        try:
            record = TransactionModel.objects.get(pk=transaction_id)
            return self._to_entity(record)
        except TransactionModel.DoesNotExist:
            return None

    def save(self, tx: Transaction) -> None:
        TransactionModel.objects.update_or_create(
            pk=tx.id,
            defaults=self._to_record(tx),
        )
        self._refresh_balance_cache(tx.account_id)

    def save_exchange_pair(self, tx_out: Transaction, tx_in: Transaction) -> None:
        with transaction.atomic():
            TransactionModel.objects.update_or_create(
                pk=tx_out.id, defaults=self._to_record(tx_out)
            )
            TransactionModel.objects.update_or_create(pk=tx_in.id, defaults=self._to_record(tx_in))
        self._refresh_balance_cache(tx_out.account_id)
        self._refresh_balance_cache(tx_in.account_id)

    def delete(self, transaction_id: UUID) -> None:
        record = TransactionModel.objects.filter(pk=transaction_id).first()
        account_id = record.account_id if record else None
        TransactionModel.objects.filter(pk=transaction_id).delete()
        if account_id:
            self._refresh_balance_cache(account_id)

    def delete_pair(self, tx_id: UUID, related_id: UUID) -> None:
        r1 = TransactionModel.objects.filter(pk=tx_id).first()
        r2 = TransactionModel.objects.filter(pk=related_id).first()
        acc1 = r1.account_id if r1 else None
        acc2 = r2.account_id if r2 else None
        with transaction.atomic():
            TransactionModel.objects.filter(pk__in=[tx_id, related_id]).delete()
        if acc1:
            self._refresh_balance_cache(acc1)
        if acc2 and acc2 != acc1:
            self._refresh_balance_cache(acc2)

    @staticmethod
    def _refresh_balance_cache(account_id: UUID) -> None:
        """Recalculate and persist the balance cache for one account."""
        try:
            account = AccountModel.objects.get(pk=account_id)
        except AccountModel.DoesNotExist:
            return
        cache: dict[str, str] = {}
        for currency in account.supported_currencies:
            txs = TransactionModel.objects.filter(account_id=account_id, currency=currency)
            income = txs.filter(
                type__in=[
                    TransactionType.INCOME.value,
                    TransactionType.EXCHANGE_IN.value,
                    TransactionType.SAVINGS_WITHDRAWAL.value,
                ]
            ).aggregate(t=Sum("amount"))["t"] or Decimal("0")
            expense = txs.filter(
                type__in=[
                    TransactionType.EXPENSE.value,
                    TransactionType.EXCHANGE_OUT.value,
                    TransactionType.SAVINGS.value,
                ]
            ).aggregate(t=Sum("amount"))["t"] or Decimal("0")
            cache[currency] = str((income - expense).quantize(Decimal("0.01")))
        AccountModel.objects.filter(pk=account_id).update(balance_cache=cache)

    def list_by_user(
        self,
        user_id: UUID,
        year: int = None,
        month: int = None,
        account_id: UUID = None,
        tx_type=None,
        category_id: UUID = None,
        min_amount=None,
        max_amount=None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Transaction]:
        qs = TransactionModel.objects.filter(user_id=user_id).order_by("-date", "-created_at")
        if year is not None:
            qs = qs.filter(date__year=year)
        if month is not None:
            qs = qs.filter(date__month=month)
        if account_id is not None:
            qs = qs.filter(account_id=account_id)
        if tx_type is not None:
            qs = qs.filter(type=tx_type.value)
        if category_id is not None:
            qs = qs.filter(category_id=category_id)
        if min_amount is not None:
            qs = qs.filter(amount__gte=min_amount)
        if max_amount is not None:
            qs = qs.filter(amount__lte=max_amount)
        return [self._to_entity(r) for r in qs[offset : offset + limit]]

    def list_by_account(
        self,
        account_id: UUID,
        year: int = None,
        month: int = None,
    ) -> list[Transaction]:
        qs = TransactionModel.objects.filter(account_id=account_id).order_by("-date", "-created_at")
        if year is not None:
            qs = qs.filter(date__year=year)
        if month is not None:
            qs = qs.filter(date__month=month)
        return [self._to_entity(r) for r in qs]

    def has_transactions_for_account(self, account_id: UUID) -> bool:
        return TransactionModel.objects.filter(account_id=account_id).exists()

    def get_base_salary_by_period(self, user_id: UUID, year: int, month: int) -> Transaction | None:
        record = TransactionModel.objects.filter(
            user_id=user_id,
            date__year=year,
            date__month=month,
            is_base_salary=True,
        ).first()
        return self._to_entity(record) if record else None

    def get_monthly_totals(self, user_id: UUID, year: int, month: int) -> tuple[Decimal, Decimal]:
        result = TransactionModel.objects.filter(
            user_id=user_id,
            date__year=year,
            date__month=month,
        ).aggregate(
            income=Sum("amount", filter=Q(type=TransactionType.INCOME.value)),
            expenses=Sum("amount", filter=Q(type=TransactionType.EXPENSE.value)),
        )
        return (
            result["income"] or Decimal("0"),
            result["expenses"] or Decimal("0"),
        )

    def get_monthly_totals_usd(
        self, user_id: UUID, year: int, month: int
    ) -> tuple[Decimal, Decimal]:
        """Return (total_income_usd, expenses_usd) using snapshots or legacy rates."""

        # Handle exchange_rate: use 1.0 if 0 or null to avoid division by zero
        safe_exchange_rate = Case(
            When(
                Q(exchange_rate__isnull=True) | Q(exchange_rate=0),
                then=Value(Decimal("1")),
            ),
            default=F("exchange_rate"),
        )
        legacy_usd_expr = ExpressionWrapper(
            F("amount") / safe_exchange_rate,
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        usd_expr = Coalesce(
            F("amount_usd"),
            legacy_usd_expr,
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        result = TransactionModel.objects.filter(
            user_id=user_id,
            date__year=year,
            date__month=month,
        ).aggregate(
            income_usd=Sum(
                usd_expr,
                filter=Q(type=TransactionType.INCOME.value),
            ),
            expenses_usd=Sum(
                usd_expr,
                filter=Q(type=TransactionType.EXPENSE.value),
            ),
        )
        return (
            result["income_usd"] or Decimal("0"),
            result["expenses_usd"] or Decimal("0"),
        )

    def get_totals_usd_between_dates(
        self, user_id: UUID, start: date, end: date
    ) -> tuple[Decimal, Decimal]:
        safe_exchange_rate = Case(
            When(
                Q(exchange_rate__isnull=True) | Q(exchange_rate=0),
                then=Value(Decimal("1")),
            ),
            default=F("exchange_rate"),
        )
        usd_expr = Coalesce(
            F("amount_usd"),
            ExpressionWrapper(
                F("amount") / safe_exchange_rate,
                output_field=DjDecimalField(max_digits=18, decimal_places=6),
            ),
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        result = TransactionModel.objects.filter(
            user_id=user_id, date__range=(start, end)
        ).aggregate(
            income_usd=Sum(usd_expr, filter=Q(type=TransactionType.INCOME.value)),
            expenses_usd=Sum(usd_expr, filter=Q(type=TransactionType.EXPENSE.value)),
        )
        return result["income_usd"] or Decimal("0"), result["expenses_usd"] or Decimal("0")

    def get_expenses_by_category_usd(
        self, user_id: UUID, year: int, month: int
    ) -> dict[UUID | None, Decimal]:
        safe_rate = Case(
            When(
                Q(exchange_rate__isnull=True) | Q(exchange_rate=0),
                then=Value(Decimal("1")),
            ),
            default=F("exchange_rate"),
        )
        legacy_usd_expr = ExpressionWrapper(
            F("amount") / safe_rate,
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        usd_expr = Coalesce(
            F("amount_usd"),
            legacy_usd_expr,
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        rows = (
            TransactionModel.objects.filter(
                user_id=user_id,
                date__year=year,
                date__month=month,
                type=TransactionType.EXPENSE.value,
            )
            .values("category_id")
            .annotate(total_usd=Sum(usd_expr))
        )
        return {r["category_id"]: r["total_usd"] or Decimal("0") for r in rows}

    def get_monthly_series(self, user_id: UUID, months: int) -> list[dict]:
        from application.clock import local_date

        safe_rate = Case(
            When(
                Q(exchange_rate__isnull=True) | Q(exchange_rate=0),
                then=Value(Decimal("1")),
            ),
            default=F("exchange_rate"),
        )
        legacy_usd_expr = ExpressionWrapper(
            F("amount") / safe_rate,
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        usd_expr = Coalesce(
            F("amount_usd"),
            legacy_usd_expr,
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        today = local_date()
        result = []
        for i in range(months - 1, -1, -1):
            # Calculate year/month going back i months
            total_months = today.year * 12 + today.month - 1 - i
            y = total_months // 12
            m = total_months % 12 + 1
            agg = TransactionModel.objects.filter(
                user_id=user_id,
                date__year=y,
                date__month=m,
            ).aggregate(
                income_usd=Sum(
                    usd_expr,
                    filter=Q(type=TransactionType.INCOME.value),
                ),
                expenses_usd=Sum(
                    usd_expr,
                    filter=Q(type=TransactionType.EXPENSE.value),
                ),
            )
            savings_usd = SavingsDepositModel.objects.filter(
                user_id=user_id,
                date__year=y,
                date__month=m,
            ).aggregate(total=Sum("amount"))["total"] or Decimal("0")

            result.append(
                {
                    "year": y,
                    "month": m,
                    "income_usd": agg["income_usd"] or Decimal("0"),
                    "expenses_usd": agg["expenses_usd"] or Decimal("0"),
                    "savings_usd": savings_usd,
                }
            )
        return result

    @staticmethod
    def _to_entity(record: TransactionModel) -> Transaction:
        return Transaction(
            id=record.id,
            user_id=record.user_id,
            account_id=record.account_id,
            type=TransactionType(record.type),
            amount=record.amount,
            currency=Currency(record.currency),
            exchange_rate=record.exchange_rate,
            amount_usd=record.amount_usd,
            conversion_source=(
                ConversionSource(record.conversion_source) if record.conversion_source else None
            ),
            conversion_observed_at=record.conversion_observed_at,
            category=IncomeCategory(record.category) if record.category else None,
            is_base_salary=record.is_base_salary,
            category_id=record.category_id,
            description=record.description,
            date=record.date,
            notes=record.notes,
            related_transaction_id=record.related_transaction_id,
            budget_plan_id=record.budget_plan_id,
            planned_item_id=record.planned_item_id,
            savings_entry_id=record.savings_entry_id,
        )

    @staticmethod
    def _to_record(tx: Transaction) -> dict:
        return {
            "user_id": tx.user_id,
            "account_id": tx.account_id,
            "type": tx.type.value,
            "amount": tx.amount,
            "currency": tx.currency.value,
            "exchange_rate": tx.exchange_rate,
            "amount_usd": tx.amount_usd,
            "conversion_source": tx.conversion_source.value if tx.conversion_source else None,
            "conversion_observed_at": tx.conversion_observed_at,
            "category": tx.category.value if tx.category else None,
            "is_base_salary": tx.is_base_salary,
            "category_id": tx.category_id,
            "description": tx.description,
            "date": tx.date,
            "notes": tx.notes,
            "related_transaction_id": tx.related_transaction_id,
            "budget_plan_id": tx.budget_plan_id,
            "planned_item_id": tx.planned_item_id,
            "savings_entry_id": tx.savings_entry_id,
        }


class DjangoInvoiceRepository(InvoiceRepository):
    def get_by_id(self, invoice_id: UUID) -> Invoice | None:
        try:
            record = InvoiceModel.objects.get(pk=invoice_id)
            return self._to_entity(record)
        except InvoiceModel.DoesNotExist:
            return None

    def save(self, invoice: Invoice) -> None:
        InvoiceModel.objects.update_or_create(
            pk=invoice.id,
            defaults=self._to_record(invoice),
        )

    def list_by_user(self, user_id: UUID) -> list[Invoice]:
        return [self._to_entity(r) for r in InvoiceModel.objects.filter(user_id=user_id)]

    def list_unpaid(self) -> list[Invoice]:
        return [self._to_entity(r) for r in InvoiceModel.objects.filter(is_paid=False)]

    def list_unpaid_by_user(self, user_id: UUID) -> list[Invoice]:
        return [
            self._to_entity(r)
            for r in InvoiceModel.objects.filter(user_id=user_id, is_paid=False).order_by(
                "due_date"
            )
        ]

    def list_all(self) -> list[Invoice]:
        return [self._to_entity(r) for r in InvoiceModel.objects.all()]

    @staticmethod
    def _to_entity(record: InvoiceModel) -> Invoice:
        return Invoice(
            id=record.id,
            user_id=record.user_id,
            vendor=record.vendor,
            amount=record.amount,
            currency=record.currency,
            due_date=record.due_date,
            is_paid=record.is_paid,
        )

    @staticmethod
    def _to_record(invoice: Invoice) -> dict:
        return {
            "user_id": invoice.user_id,
            "vendor": invoice.vendor,
            "amount": invoice.amount,
            "currency": invoice.currency,
            "due_date": invoice.due_date,
            "is_paid": invoice.is_paid,
        }


class DjangoExpenseRepository(ExpenseRepository):
    def get_by_id(self, expense_id: UUID) -> Expense | None:
        try:
            record = ExpenseModel.objects.get(pk=expense_id)
            return self._to_entity(record)
        except ExpenseModel.DoesNotExist:
            return None

    def save(self, expense: Expense) -> None:
        ExpenseModel.objects.update_or_create(
            pk=expense.id,
            defaults=self._to_record(expense),
        )

    def list_by_period(self, year: int, month: int) -> list[Expense]:
        return [
            self._to_entity(r)
            for r in ExpenseModel.objects.filter(date__year=year, date__month=month)
        ]

    def list_by_category(self, category: str) -> list[Expense]:
        return [self._to_entity(r) for r in ExpenseModel.objects.filter(category=category)]

    def list_between_dates(self, start: date, end: date) -> list[Expense]:
        return [self._to_entity(r) for r in ExpenseModel.objects.filter(date__range=(start, end))]

    @staticmethod
    def _to_entity(record: ExpenseModel) -> Expense:
        return Expense(
            id=record.id,
            user_id=record.user_id,
            description=record.description,
            amount=record.amount,
            currency=record.currency,
            category=record.category,
            date=record.date,
            invoice_id=record.invoice_id,
            expense_category_id=record.expense_category_id,
        )

    @staticmethod
    def _to_record(expense: Expense) -> dict:
        return {
            "user_id": expense.user_id,
            "description": expense.description,
            "amount": expense.amount,
            "currency": expense.currency,
            "category": expense.category,
            "date": expense.date,
            "invoice_id": expense.invoice_id,
            "expense_category_id": expense.expense_category_id,
        }


class DjangoExpenseCategoryRepository(ExpenseCategoryRepository):
    def get_by_id(self, category_id: UUID) -> ExpenseCategory | None:
        try:
            record = ExpenseCategoryModel.objects.get(pk=category_id)
            return self._to_entity(record)
        except ExpenseCategoryModel.DoesNotExist:
            return None

    def get_by_name(self, user_id: UUID, name: str) -> ExpenseCategory | None:
        try:
            record = ExpenseCategoryModel.objects.get(user_id=user_id, name=name)
            return self._to_entity(record)
        except ExpenseCategoryModel.DoesNotExist:
            return None

    def exists_by_name_and_user(self, name: str, user_id: UUID) -> bool:
        return ExpenseCategoryModel.objects.filter(name=name, user_id=user_id).exists()

    def save(self, category: ExpenseCategory) -> None:
        ExpenseCategoryModel.objects.update_or_create(
            pk=category.id,
            defaults={
                "user_id": category.user_id,
                "name": category.name,
                "parent_category_id": category.parent_category_id,
                "is_fixed_expense": category.is_fixed_expense,
                "default_amount_usd": category.default_amount_usd,
            },
        )

    def delete(self, category_id: UUID) -> None:
        from domain.exceptions.finance import ExpenseCategoryInUseError

        if ExpenseCategoryModel.objects.filter(parent_category_id=category_id).exists():
            raise ExpenseCategoryInUseError()
        if (
            TransactionModel.objects.filter(category_id=category_id).exists()
            or PlannedItemModel.objects.filter(category_id=category_id).exists()
            or ExpenseModel.objects.filter(expense_category_id=category_id).exists()
        ):
            raise ExpenseCategoryInUseError()
        ExpenseCategoryModel.objects.filter(pk=category_id).delete()

    def list_by_user(self, user_id: UUID) -> list[ExpenseCategory]:
        return [
            self._to_entity(r)
            for r in ExpenseCategoryModel.objects.filter(user_id=user_id).order_by("name")
        ]

    @staticmethod
    def _to_entity(record: ExpenseCategoryModel) -> ExpenseCategory:
        return ExpenseCategory(
            id=record.id,
            user_id=record.user_id,
            name=record.name,
            parent_category_id=record.parent_category_id,
            is_fixed_expense=record.is_fixed_expense,
            default_amount_usd=record.default_amount_usd,
        )


class DjangoSavingsGoalRepository(SavingsGoalRepository):
    def get_by_id(self, goal_id: UUID) -> SavingsGoal | None:
        try:
            record = SavingsGoalModel.objects.get(pk=goal_id)
            return self._to_entity(record)
        except SavingsGoalModel.DoesNotExist:
            return None

    def save(self, goal: SavingsGoal) -> None:
        SavingsGoalModel.objects.update_or_create(
            pk=goal.id,
            defaults={
                "user_id": goal.user_id,
                "motive": goal.motive,
                "target_amount_usd": goal.target_amount_usd,
                "expected_monthly_contribution": goal.expected_monthly_contribution,
                "is_completed": goal.is_completed,
                "deadline": goal.deadline,
                "priority": goal.priority,
                "category": goal.category.value,
            },
        )

    def list_by_user(self, user_id: UUID) -> list[SavingsGoal]:
        return [
            self._to_entity(r)
            for r in SavingsGoalModel.objects.filter(user_id=user_id).order_by(
                "priority", "created_at"
            )
        ]

    @staticmethod
    def _to_entity(record: SavingsGoalModel) -> SavingsGoal:
        return SavingsGoal(
            id=record.id,
            user_id=record.user_id,
            motive=record.motive,
            target_amount_usd=record.target_amount_usd,
            expected_monthly_contribution=record.expected_monthly_contribution,
            is_completed=record.is_completed,
            deadline=record.deadline,
            priority=record.priority,
            category=SavingsGoalCategory(record.category)
            if record.category
            else SavingsGoalCategory.OTHER,
        )


class DjangoSavingsDepositRepository(SavingsDepositRepository):
    def get_by_id(self, deposit_id: UUID) -> SavingsDeposit | None:
        try:
            return self._to_entity(SavingsDepositModel.objects.get(pk=deposit_id))
        except SavingsDepositModel.DoesNotExist:
            return None

    def delete(self, deposit_id: UUID) -> None:
        SavingsDepositModel.objects.filter(pk=deposit_id).delete()

    def save(self, deposit: SavingsDeposit) -> None:
        SavingsDepositModel.objects.update_or_create(
            pk=deposit.id,
            defaults={
                "user_id": deposit.user_id,
                "goal_id": deposit.goal_id,
                "account_id": deposit.account_id,
                "amount": deposit.amount,
                "currency": deposit.currency.value,
                "date": deposit.date,
                "notes": deposit.notes,
                "entry_type": deposit.entry_type.value,
                "amount_usd": deposit.amount_usd,
                "conversion_source": (
                    deposit.conversion_source.value if deposit.conversion_source else None
                ),
                "conversion_observed_at": deposit.conversion_observed_at,
            },
        )

    def list_by_goal(self, goal_id: UUID) -> list[SavingsDeposit]:
        return [
            self._to_entity(r)
            for r in SavingsDepositModel.objects.filter(goal_id=goal_id).order_by("date")
        ]

    def get_monthly_savings_usd(self, user_id: UUID, year: int, month: int) -> Decimal:
        signed_amount = Case(
            When(
                entry_type=SavingsEntryType.WITHDRAWAL.value,
                then=ExpressionWrapper(
                    Coalesce(F("amount_usd"), F("amount")) * Value(Decimal("-1")),
                    output_field=DjDecimalField(max_digits=18, decimal_places=6),
                ),
            ),
            default=Coalesce(F("amount_usd"), F("amount")),
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        result = SavingsDepositModel.objects.filter(
            user_id=user_id,
            date__year=year,
            date__month=month,
        ).aggregate(total=Sum(signed_amount))
        return result["total"] or Decimal("0")

    def get_savings_usd_between_dates(
        self, user_id: UUID, start: date, end: date
    ) -> Decimal:
        signed_amount = Case(
            When(
                entry_type=SavingsEntryType.WITHDRAWAL.value,
                then=ExpressionWrapper(
                    Coalesce(F("amount_usd"), F("amount")) * Value(Decimal("-1")),
                    output_field=DjDecimalField(max_digits=18, decimal_places=6),
                ),
            ),
            default=Coalesce(F("amount_usd"), F("amount")),
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        result = SavingsDepositModel.objects.filter(
            user_id=user_id, date__range=(start, end)
        ).aggregate(total=Sum(signed_amount))
        return result["total"] or Decimal("0")

    def get_total_deposited_usd(self, goal_id: UUID) -> Decimal:
        signed_amount = Case(
            When(
                entry_type=SavingsEntryType.WITHDRAWAL.value,
                then=ExpressionWrapper(
                    Coalesce(F("amount_usd"), F("amount")) * Value(Decimal("-1")),
                    output_field=DjDecimalField(max_digits=18, decimal_places=6),
                ),
            ),
            default=Coalesce(F("amount_usd"), F("amount")),
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        result = SavingsDepositModel.objects.filter(
            goal_id=goal_id,
        ).aggregate(total=Sum(signed_amount))
        return result["total"] or Decimal("0")

    def get_monthly_deposits_by_goal(
        self, user_id: UUID, year: int, month: int
    ) -> list[tuple[UUID, Decimal]]:
        signed_amount = Case(
            When(
                entry_type=SavingsEntryType.WITHDRAWAL.value,
                then=ExpressionWrapper(
                    Coalesce(F("amount_usd"), F("amount")) * Value(Decimal("-1")),
                    output_field=DjDecimalField(max_digits=18, decimal_places=6),
                ),
            ),
            default=Coalesce(F("amount_usd"), F("amount")),
            output_field=DjDecimalField(max_digits=18, decimal_places=6),
        )
        rows = (
            SavingsDepositModel.objects.filter(
                user_id=user_id,
                date__year=year,
                date__month=month,
            )
            .values("goal_id")
            .annotate(total=Sum(signed_amount))
        )
        return [(r["goal_id"], r["total"] or Decimal("0")) for r in rows]

    @staticmethod
    def _to_entity(record: SavingsDepositModel) -> SavingsDeposit:
        return SavingsDeposit(
            id=record.id,
            user_id=record.user_id,
            goal_id=record.goal_id,
            account_id=record.account_id,
            amount=record.amount,
            currency=Currency(record.currency),
            date=record.date,
            notes=record.notes,
            entry_type=SavingsEntryType(record.entry_type),
            amount_usd=record.amount_usd,
            conversion_source=(
                ConversionSource(record.conversion_source) if record.conversion_source else None
            ),
            conversion_observed_at=record.conversion_observed_at,
        )


class DjangoBudgetPlanRepository(BudgetPlanRepository):
    def get_by_user_and_period(
        self,
        user_id: UUID,
        year: int,
        month: int,
        period_type: str = "monthly",
        biweekly_period: int | None = None,
    ) -> BudgetPlan | None:
        try:
            record = BudgetPlanModel.objects.get(
                user_id=user_id,
                year=year,
                month=month,
                period_type=period_type,
                biweekly_period=biweekly_period,
            )
            return self._to_entity(record)
        except BudgetPlanModel.DoesNotExist:
            return None

    def get_by_id(self, plan_id: UUID) -> BudgetPlan | None:
        try:
            record = BudgetPlanModel.objects.get(pk=plan_id)
            return self._to_entity(record)
        except BudgetPlanModel.DoesNotExist:
            return None

    def list_by_user(self, user_id: UUID) -> list[BudgetPlan]:
        return [
            self._to_entity(r)
            for r in BudgetPlanModel.objects.filter(user_id=user_id).order_by("-year", "-month")
        ]

    def save(self, plan: BudgetPlan) -> None:
        BudgetPlanModel.objects.update_or_create(
            pk=plan.id,
            defaults={
                "user_id": plan.user_id,
                "year": plan.year,
                "month": plan.month,
                "budget_usd": plan.budget_usd,
                "income_usd": plan.income_usd,
                "period_type": plan.period_type.value,
                "biweekly_period": plan.biweekly_period,
                "funding_reference_year": plan.funding_reference_year,
                "funding_reference_month": plan.funding_reference_month,
            },
        )

    def delete(self, plan_id: UUID) -> None:
        BudgetPlanModel.objects.filter(pk=plan_id).delete()

    def save_planned_items(self, items: list[PlannedItem]) -> None:
        for item in items:
            PlannedItemModel.objects.update_or_create(
                pk=item.id,
                defaults={
                    "plan_id": item.plan_id,
                    "category_id": item.category_id,
                    "savings_goal_id": item.savings_goal_id,
                    "planned_amount_usd": item.planned_amount_usd,
                    "notes": item.notes,
                },
            )

    def list_planned_items(self, plan_id: UUID) -> list[PlannedItem]:
        return [
            PlannedItem(
                id=r.id,
                plan_id=r.plan_id,
                category_id=r.category_id,
                savings_goal_id=r.savings_goal_id,
                planned_amount_usd=r.planned_amount_usd,
                notes=r.notes,
            )
            for r in PlannedItemModel.objects.filter(plan_id=plan_id)
        ]

    def save_funding_allocation(self, allocation: BudgetFundingAllocation) -> None:
        BudgetFundingAllocationModel.objects.update_or_create(
            pk=allocation.id,
            defaults={
                "plan_id": allocation.plan_id,
                "amount_usd": allocation.amount_usd,
                "source": allocation.source.value,
                "note": allocation.note,
            },
        )

    def get_funding_allocation(self, allocation_id: UUID) -> BudgetFundingAllocation | None:
        try:
            record = BudgetFundingAllocationModel.objects.get(pk=allocation_id)
        except BudgetFundingAllocationModel.DoesNotExist:
            return None
        return BudgetFundingAllocation(
            id=record.id,
            plan_id=record.plan_id,
            amount_usd=record.amount_usd,
            source=BudgetFundingSource(record.source),
            note=record.note,
        )

    def list_funding_allocations(self, plan_id: UUID) -> list[BudgetFundingAllocation]:
        return [
            BudgetFundingAllocation(
                id=r.id,
                plan_id=r.plan_id,
                amount_usd=r.amount_usd,
                source=BudgetFundingSource(r.source),
                note=r.note,
            )
            for r in BudgetFundingAllocationModel.objects.filter(plan_id=plan_id)
        ]

    def delete_funding_allocation(self, allocation_id: UUID) -> None:
        BudgetFundingAllocationModel.objects.filter(pk=allocation_id).delete()

    def delete_planned_item(self, item_id: UUID) -> None:
        PlannedItemModel.objects.filter(pk=item_id).delete()

    def get_planned_item_by_category(
        self, plan_id: UUID, category_id: UUID | None, notes: str | None = None
    ) -> PlannedItem | None:
        filters = {"plan_id": plan_id, "category_id__isnull": True} if category_id is None else {"plan_id": plan_id, "category_id": category_id}
        filters["notes__exact"] = notes
        try:
            record = PlannedItemModel.objects.get(**filters)
            return PlannedItem(
                id=record.id,
                plan_id=record.plan_id,
                category_id=record.category_id,
                savings_goal_id=record.savings_goal_id,
                planned_amount_usd=record.planned_amount_usd,
                notes=record.notes,
            )
        except PlannedItemModel.DoesNotExist:
            return None

    @staticmethod
    def _to_entity(record: BudgetPlanModel) -> BudgetPlan:
        return BudgetPlan(
            id=record.id,
            user_id=record.user_id,
            year=record.year,
            month=record.month,
            budget_usd=record.budget_usd,
            income_usd=record.income_usd,
            period_type=record.period_type,
            biweekly_period=record.biweekly_period,
            funding_reference_year=record.funding_reference_year,
            funding_reference_month=record.funding_reference_month,
        )


class DjangoSavingsDistributionRepository(SavingsDistributionRepository):
    def get_by_user_and_period(
        self, user_id: UUID, year: int, month: int
    ) -> SavingsDistributionPlan | None:
        try:
            record = SavingsDistributionPlanModel.objects.prefetch_related("items").get(
                user_id=user_id, year=year, month=month
            )
            return self._to_entity(record)
        except SavingsDistributionPlanModel.DoesNotExist:
            return None

    def save(self, plan: SavingsDistributionPlan) -> None:
        from django.db import transaction as db_tx

        with db_tx.atomic():
            plan_record, _ = SavingsDistributionPlanModel.objects.update_or_create(
                pk=plan.id,
                defaults={
                    "user_id": plan.user_id,
                    "year": plan.year,
                    "month": plan.month,
                    "total_planned_usd": plan.total_planned_usd,
                },
            )
            # Replace all items
            SavingsDistributionItemModel.objects.filter(plan_id=plan.id).delete()
            for item in plan.items:
                SavingsDistributionItemModel.objects.create(
                    id=item.id,
                    plan_id=plan.id,
                    goal_id=item.goal_id,
                    planned_usd=item.planned_usd,
                )

    def list_by_user(self, user_id: UUID) -> list[SavingsDistributionPlan]:
        return [
            self._to_entity(r)
            for r in SavingsDistributionPlanModel.objects.prefetch_related("items")
            .filter(user_id=user_id)
            .order_by("-year", "-month")
        ]

    @staticmethod
    def _to_entity(record: SavingsDistributionPlanModel) -> SavingsDistributionPlan:
        items = [
            SavingsDistributionItem(
                id=item.id,
                plan_id=item.plan_id,
                goal_id=item.goal_id,
                planned_usd=item.planned_usd,
            )
            for item in record.items.all()
        ]
        return SavingsDistributionPlan(
            id=record.id,
            user_id=record.user_id,
            year=record.year,
            month=record.month,
            total_planned_usd=record.total_planned_usd,
            items=items,
        )


# DH10 — User exchange rates


class DjangoUserExchangeRateRepository(UserExchangeRateRepository):
    def get_by_user_and_period(
        self, user_id: UUID, year: int, month: int
    ) -> UserExchangeRate | None:
        try:
            record = UserExchangeRateModel.objects.get(user_id=user_id, year=year, month=month)
            return self._to_entity(record)
        except UserExchangeRateModel.DoesNotExist:
            return None

    def save(self, rate: UserExchangeRate) -> None:
        UserExchangeRateModel.objects.update_or_create(
            pk=rate.id,
            defaults={
                "user_id": rate.user_id,
                "year": rate.year,
                "month": rate.month,
                "usd_ves": rate.usd_ves,
            },
        )

    def list_by_user(self, user_id: UUID) -> list[UserExchangeRate]:
        return [
            self._to_entity(r)
            for r in UserExchangeRateModel.objects.filter(user_id=user_id).order_by(
                "-year", "-month"
            )
        ]

    @staticmethod
    def _to_entity(record: UserExchangeRateModel) -> UserExchangeRate:
        return UserExchangeRate(
            id=record.id,
            user_id=record.user_id,
            year=record.year,
            month=record.month,
            usd_ves=record.usd_ves,
        )


# F10 — Recurring transactions


class DjangoRecurringTransactionRepository(RecurringTransactionRepository):
    def get_by_id(self, rt_id: UUID) -> RecurringTransaction | None:
        try:
            record = RecurringTransactionModel.objects.get(pk=rt_id)
            return self._to_entity(record)
        except RecurringTransactionModel.DoesNotExist:
            return None

    def save(self, rt: RecurringTransaction) -> None:
        RecurringTransactionModel.objects.update_or_create(
            pk=rt.id,
            defaults={
                "user_id": rt.user_id,
                "account_id": rt.account_id,
                "type": rt.type.value,
                "amount": rt.amount,
                "currency": rt.currency.value,
                "description": rt.description,
                "category_id": rt.category_id,
                "frequency": rt.frequency.value,
                "day": rt.day,
                "is_active": rt.is_active,
                "last_generated": rt.last_generated,
            },
        )

    def list_by_user(self, user_id: UUID) -> list[RecurringTransaction]:
        return [
            self._to_entity(r)
            for r in RecurringTransactionModel.objects.filter(user_id=user_id).order_by(
                "description"
            )
        ]

    def delete(self, rt_id: UUID) -> None:
        RecurringTransactionModel.objects.filter(pk=rt_id).delete()

    def list_active_due(self, as_of_date: "date") -> list[RecurringTransaction]:
        """Return active recurring transactions whose next fire date is <= as_of_date."""

        records = RecurringTransactionModel.objects.filter(is_active=True)
        due = []
        for record in records:
            next_fire = self._next_fire_date(record, as_of_date)
            if next_fire <= as_of_date:
                due.append(self._to_entity(record))
        return due

    @staticmethod
    def _next_fire_date(record: RecurringTransactionModel, as_of_date: "date") -> "date":
        """Calculate the next fire date for a recurring transaction."""
        import calendar
        from datetime import date as date_type
        from datetime import timedelta

        if record.frequency == "monthly":
            # Day of month; clamp to last day of month
            last_gen = record.last_generated
            if last_gen is None:
                # Never generated → fire on the configured day of current month
                year, month = as_of_date.year, as_of_date.month
            else:
                # Next month after last generation
                year = last_gen.year + (1 if last_gen.month == 12 else 0)
                month = 1 if last_gen.month == 12 else last_gen.month + 1
            max_day = calendar.monthrange(year, month)[1]
            day = min(record.day, max_day)
            return date_type(year, month, day)
        else:  # weekly
            # day = 0 (Mon) … 6 (Sun)
            last_gen = record.last_generated
            if last_gen is None:
                ref = as_of_date
            else:
                ref = last_gen + timedelta(days=1)
            # Find next occurrence of the configured weekday on or after ref
            days_ahead = (record.day - ref.weekday()) % 7
            return ref + timedelta(days=days_ahead)

    @staticmethod
    def _to_entity(record: RecurringTransactionModel) -> RecurringTransaction:
        return RecurringTransaction(
            id=record.id,
            user_id=record.user_id,
            account_id=record.account_id,
            type=TransactionType(record.type),
            amount=record.amount,
            currency=Currency(record.currency),
            description=record.description,
            category_id=record.category_id,
            frequency=Frequency(record.frequency),
            day=record.day,
            is_active=record.is_active,
            last_generated=record.last_generated,
        )


# DB7 — Monthly snapshot


class DjangoMonthlySnapshotRepository(MonthlySnapshotRepository):
    def get_by_user_and_period(
        self, user_id: UUID, year: int, month: int
    ) -> MonthlySnapshot | None:
        try:
            record = MonthlySnapshotModel.objects.get(user_id=user_id, year=year, month=month)
            return self._to_entity(record)
        except MonthlySnapshotModel.DoesNotExist:
            return None

    def save(self, snapshot: MonthlySnapshot) -> None:
        MonthlySnapshotModel.objects.update_or_create(
            user_id=snapshot.user_id,
            year=snapshot.year,
            month=snapshot.month,
            defaults={
                "income_usd": snapshot.income_usd,
                "expenses_usd": snapshot.expenses_usd,
                "savings_usd": snapshot.savings_usd,
                "net_worth_usd": snapshot.net_worth_usd,
                "computed_at": snapshot.computed_at,
            },
        )

    def list_by_user(self, user_id: UUID) -> list[MonthlySnapshot]:
        return [
            self._to_entity(r)
            for r in MonthlySnapshotModel.objects.filter(user_id=user_id).order_by("year", "month")
        ]

    @staticmethod
    def _to_entity(record: MonthlySnapshotModel) -> MonthlySnapshot:
        return MonthlySnapshot(
            id=record.id,
            user_id=record.user_id,
            year=record.year,
            month=record.month,
            income_usd=record.income_usd,
            expenses_usd=record.expenses_usd,
            savings_usd=record.savings_usd,
            net_worth_usd=record.net_worth_usd,
            computed_at=record.computed_at,
        )


# BL3 — Reference market rates


class DjangoMarketRateRepository(MarketRateRepository):
    def save(self, rate: MarketRate) -> None:
        MarketRateModel.objects.create(
            id=rate.id,
            source=rate.source.value,
            currency_pair=rate.currency_pair,
            rate=rate.rate,
            fetched_at=rate.fetched_at,
            status=rate.status,
            error=rate.error,
        )

    def get_latest(self, source: RateSource, currency_pair: str) -> MarketRate | None:
        try:
            record = (
                MarketRateModel.objects.filter(
                    source=source.value,
                    currency_pair=currency_pair,
                    status="success",
                    rate__isnull=False,
                )
                .order_by("-fetched_at")
                .first()
            )
            return self._to_entity(record) if record else None
        except MarketRateModel.DoesNotExist:
            return None

    def list_latest_all(self) -> list[MarketRate]:
        from django.db.models import Max

        latest_ids = (
            MarketRateModel.objects.values("source", "currency_pair")
            .annotate(latest=Max("fetched_at"))
            .values_list("source", "currency_pair", "latest")
        )
        result = []
        for source, currency_pair, fetched_at in latest_ids:
            record = (
                MarketRateModel.objects.filter(
                    source=source, currency_pair=currency_pair, fetched_at=fetched_at
                )
                .order_by("-fetched_at")
                .first()
            )
            if record:
                result.append(self._to_entity(record))
        return result

    def delete_older_than(self, cutoff: datetime) -> int:
        deleted, _ = MarketRateModel.objects.filter(fetched_at__lt=cutoff).delete()
        return deleted

    @staticmethod
    def _to_entity(record: MarketRateModel) -> MarketRate:
        return MarketRate(
            id=record.id,
            source=RateSource(record.source),
            currency_pair=record.currency_pair,
            rate=record.rate,
            fetched_at=record.fetched_at,
            status=record.status,
            error=record.error,
        )


# BL2 — Debt repositories


class DjangoDebtRepository(DebtRepository):
    def save(self, debt: Debt) -> Debt:
        DebtModel.objects.update_or_create(
            pk=debt.id,
            defaults={
                "user_id": debt.user_id,
                "creditor": debt.creditor,
                "type": debt.type.value,
                "currency": debt.currency.value,
                "original_amount": debt.original_amount,
                "outstanding_balance": debt.outstanding_balance,
                "interest_rate": debt.interest_rate,
                "description": debt.description,
                "due_date": debt.due_date,
                "status": debt.status.value,
            },
        )
        return debt

    def get_by_id(self, debt_id: UUID) -> Debt | None:
        try:
            return self._to_entity(DebtModel.objects.get(pk=debt_id))
        except DebtModel.DoesNotExist:
            return None

    def list_by_user(self, user_id: UUID) -> list[Debt]:
        return [
            self._to_entity(r)
            for r in DebtModel.objects.filter(user_id=user_id).order_by("-created_at")
        ]

    def list_active_by_user(self, user_id: UUID) -> list[Debt]:
        return [
            self._to_entity(r)
            for r in DebtModel.objects.filter(user_id=user_id, status="active").order_by(
                "-created_at"
            )
        ]

    def delete(self, debt_id: UUID) -> None:
        DebtModel.objects.filter(pk=debt_id).delete()

    @staticmethod
    def _to_entity(record: DebtModel) -> Debt:
        return Debt(
            id=record.id,
            user_id=record.user_id,
            creditor=record.creditor,
            type=DebtType(record.type),
            currency=Currency(record.currency),
            original_amount=record.original_amount,
            outstanding_balance=record.outstanding_balance,
            interest_rate=record.interest_rate,
            description=record.description,
            due_date=record.due_date,
            status=DebtStatus(record.status),
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class DjangoDebtPaymentRepository(DebtPaymentRepository):
    def save(self, payment: DebtPayment) -> DebtPayment:
        DebtPaymentModel.objects.update_or_create(
            pk=payment.id,
            defaults={
                "debt_id": payment.debt_id,
                "user_id": payment.user_id,
                "amount": payment.amount,
                "payment_date": payment.payment_date,
                "note": payment.note,
            },
        )
        return payment

    def get_by_id(self, payment_id: UUID) -> DebtPayment | None:
        try:
            return self._to_entity(DebtPaymentModel.objects.get(pk=payment_id))
        except DebtPaymentModel.DoesNotExist:
            return None

    def list_by_debt(self, debt_id: UUID) -> list[DebtPayment]:
        return [
            self._to_entity(r)
            for r in DebtPaymentModel.objects.filter(debt_id=debt_id).order_by("-payment_date")
        ]

    def delete(self, payment_id: UUID) -> None:
        DebtPaymentModel.objects.filter(pk=payment_id).delete()

    @staticmethod
    def _to_entity(record: DebtPaymentModel) -> DebtPayment:
        return DebtPayment(
            id=record.id,
            debt_id=record.debt_id,
            user_id=record.user_id,
            amount=record.amount,
            payment_date=record.payment_date,
            note=record.note,
            created_at=record.created_at,
        )
