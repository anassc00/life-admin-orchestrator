import uuid

from django.db import models
from django.db.models import Q


class AccountModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=20)
    supported_currencies = models.JSONField(default=list)
    default_currencies = models.JSONField(default=list)
    # A1 — Materialised balance cache (currency → amount string) updated on every write
    balance_cache = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts"
        unique_together = [("user_id", "name")]

    def __str__(self) -> str:
        return f"Account({self.name}, {self.type})"


class TransactionModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    account = models.ForeignKey(
        AccountModel,
        on_delete=models.PROTECT,
        related_name="transactions",
    )
    type = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=18, decimal_places=6)
    currency = models.CharField(max_length=10)
    exchange_rate = models.DecimalField(max_digits=18, decimal_places=6)
    # Conversion snapshot used by the new USD-normalised finance model.
    amount_usd = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    conversion_source = models.CharField(max_length=20, null=True, blank=True)
    conversion_observed_at = models.DateTimeField(null=True, blank=True)
    # DEPRECATED: almacena el enum IncomeCategory como string (salary / professional_fees /
    # other_payments) para transacciones de tipo INCOME. No usar para gastos — para eso existe
    # category_id (FK a ExpenseCategoryModel). Eliminación planeada en v2.0 tras crear un campo
    # dedicado income_category con choices explícitos y migrar los valores existentes.
    category = models.CharField(max_length=50, null=True, blank=True)
    is_base_salary = models.BooleanField(default=False)
    category_id = models.UUIDField(null=True, blank=True)
    budget_plan_id = models.UUIDField(null=True, blank=True, db_index=True)
    planned_item_id = models.UUIDField(null=True, blank=True, db_index=True)
    savings_entry_id = models.UUIDField(null=True, blank=True, db_index=True)
    description = models.CharField(max_length=500, null=True, blank=True)
    date = models.DateField()
    notes = models.TextField(null=True, blank=True)
    related_transaction = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="linked_transaction",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "transactions"
        constraints = [
            models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="tx_currency_supported",
            ),
        ]
        indexes = [
            # Covers list_by_user filtered by date range (main transactions endpoint)
            models.Index(fields=["user_id", "date"], name="tx_user_date_idx"),
            # Covers list_by_account (balance history endpoint)
            models.Index(fields=["account_id", "date"], name="tx_account_date_idx"),
            # DB5 — Covers delete_account ownership check (verify account belongs to user)
            models.Index(fields=["account_id", "user_id"], name="tx_account_user_idx"),
        ]

    def __str__(self) -> str:
        return f"Transaction({self.type}, {self.amount} {self.currency})"


class ExpenseCategoryModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    name = models.CharField(max_length=255)
    parent_category_id = models.UUIDField(null=True, blank=True, db_index=True)
    is_fixed_expense = models.BooleanField(default=False)
    default_amount_usd = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "expense_categories"
        unique_together = [("user_id", "name")]

    def __str__(self) -> str:
        return f"ExpenseCategory({self.name})"


class SavingsGoalModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    motive = models.CharField(max_length=500)
    target_amount_usd = models.DecimalField(max_digits=14, decimal_places=2)
    expected_monthly_contribution = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    is_completed = models.BooleanField(default=False)
    deadline = models.DateField(null=True, blank=True)  # SA7
    priority = models.IntegerField(default=0)  # SA5 — lower = higher priority
    category = models.CharField(max_length=30, default="other")  # SA8
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "savings_goals"

    def __str__(self) -> str:
        return f"SavingsGoal({self.motive}, ${self.target_amount_usd})"


class SavingsDepositModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    goal = models.ForeignKey(
        SavingsGoalModel,
        on_delete=models.PROTECT,  # SA9 — prevent orphaned deposits
        related_name="deposits",
    )
    account = models.ForeignKey(
        AccountModel,
        on_delete=models.PROTECT,
        related_name="savings_deposits",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=6)
    entry_type = models.CharField(max_length=20, default="contribution")
    amount_usd = models.DecimalField(max_digits=14, decimal_places=6, null=True, blank=True)
    conversion_source = models.CharField(max_length=20, null=True, blank=True)
    conversion_observed_at = models.DateTimeField(null=True, blank=True)
    currency = models.CharField(max_length=10)
    date = models.DateField()
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "savings_deposits"
        constraints = [
            models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="savings_currency_supported",
            ),
        ]
        indexes = [
            # Covers get_monthly_savings_usd (user_id + date range)
            models.Index(fields=["user_id", "date"], name="deposit_user_date_idx"),
        ]

    def __str__(self) -> str:
        return f"SavingsDeposit({self.amount} {self.currency})"


class BudgetPlanModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    year = models.IntegerField()
    month = models.IntegerField()
    budget_usd = models.DecimalField(max_digits=14, decimal_places=2)
    # Legacy column name retained; interpreted as optional funds available for the plan.
    income_usd = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    period_type = models.CharField(max_length=20, default="monthly")
    biweekly_period = models.PositiveSmallIntegerField(null=True, blank=True)
    funding_reference_year = models.IntegerField(null=True, blank=True)
    funding_reference_month = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "budget_plans"
        constraints = [
            models.UniqueConstraint(
                fields=["user_id", "year", "month", "period_type"],
                condition=Q(period_type="monthly"),
                name="budget_monthly_unique",
            ),
            models.UniqueConstraint(
                fields=["user_id", "year", "month", "period_type", "biweekly_period"],
                condition=Q(period_type="biweekly"),
                name="budget_biweekly_unique",
            ),
        ]
        indexes = [
            models.Index(fields=["user_id", "year", "month"], name="budget_user_period_idx"),
        ]

    def __str__(self) -> str:
        return f"BudgetPlan({self.year}-{self.month:02d}, ${self.budget_usd})"


class PlannedItemModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(
        BudgetPlanModel,
        on_delete=models.CASCADE,
        related_name="planned_items",
    )
    category_id = models.UUIDField(null=True, blank=True)
    savings_goal_id = models.UUIDField(null=True, blank=True, db_index=True)
    planned_amount_usd = models.DecimalField(max_digits=14, decimal_places=2)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "planned_items"

    def __str__(self) -> str:
        return f"PlannedItem(${self.planned_amount_usd})"


class BudgetFundingAllocationModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(
        BudgetPlanModel,
        on_delete=models.CASCADE,
        related_name="funding_allocations",
    )
    amount_usd = models.DecimalField(max_digits=14, decimal_places=2)
    source = models.CharField(max_length=20)
    note = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "budget_funding_allocations"
        indexes = [models.Index(fields=["plan", "created_at"])]


class InvoiceModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    vendor = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="VES")
    due_date = models.DateField()
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "invoices"
        constraints = [
            models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="invoice_currency_supported",
            ),
        ]

    def __str__(self) -> str:
        return f"Invoice({self.vendor}, {self.amount} {self.currency})"


class ExpenseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    description = models.TextField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="VES")
    category = models.CharField(max_length=100)
    # DB4 — FK normalizada a ExpenseCategoryModel; NULL si el string de categoría
    # generado por IA no pudo resolverse a una categoría estructurada del usuario.
    expense_category = models.ForeignKey(
        ExpenseCategoryModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
        db_column="expense_category_id",
    )
    date = models.DateField()
    invoice = models.ForeignKey(
        InvoiceModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoice_expenses",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "expenses"
        constraints = [
            models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="expense_currency_supported",
            ),
        ]

    def __str__(self) -> str:
        return f"Expense({self.category}, {self.amount} {self.currency})"


# SA3 — Monthly savings distribution plan


class SavingsDistributionPlanModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    year = models.IntegerField()
    month = models.IntegerField()
    total_planned_usd = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "savings_distribution_plans"
        unique_together = [("user_id", "year", "month")]

    def __str__(self) -> str:
        return f"SavingsDistributionPlan({self.year}-{self.month:02d}, ${self.total_planned_usd})"


class SavingsDistributionItemModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(
        SavingsDistributionPlanModel,
        on_delete=models.CASCADE,
        related_name="items",
    )
    goal = models.ForeignKey(
        SavingsGoalModel,
        on_delete=models.CASCADE,
        related_name="distribution_items",
    )
    planned_usd = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        db_table = "savings_distribution_items"
        unique_together = [("plan_id", "goal_id")]

    def __str__(self) -> str:
        return f"SavingsDistributionItem(${self.planned_usd})"


# DH10 — User-configured exchange rates per month


class UserExchangeRateModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    year = models.IntegerField()
    month = models.IntegerField()
    usd_ves = models.DecimalField(max_digits=14, decimal_places=4)  # VES per 1 USD
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_exchange_rates"
        unique_together = [("user_id", "year", "month")]

    def __str__(self) -> str:
        return f"UserExchangeRate({self.year}-{self.month:02d}, VES={self.usd_ves})"


# F10 — Recurring transactions


class RecurringTransactionModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    account = models.ForeignKey(
        AccountModel,
        on_delete=models.CASCADE,
        related_name="recurring_transactions",
    )
    type = models.CharField(max_length=20)  # income or expense
    amount = models.DecimalField(max_digits=18, decimal_places=6)
    currency = models.CharField(max_length=10)
    description = models.CharField(max_length=500)
    category_id = models.UUIDField(null=True, blank=True)
    frequency = models.CharField(max_length=20, default="monthly")  # monthly or weekly
    day = models.IntegerField(default=1)  # day_of_month (1-28) or day_of_week (0-6)
    is_active = models.BooleanField(default=True)
    last_generated = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "recurring_transactions"
        constraints = [
            models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="recurring_currency_supported",
            ),
        ]

    def __str__(self) -> str:
        return f"RecurringTransaction({self.type}, {self.amount} {self.currency}, {self.frequency})"


# DB7 — Monthly financial snapshot for annual report optimisation


class MonthlySnapshotModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    year = models.IntegerField()
    month = models.IntegerField()
    income_usd = models.DecimalField(max_digits=18, decimal_places=6)
    expenses_usd = models.DecimalField(max_digits=18, decimal_places=6)
    savings_usd = models.DecimalField(max_digits=18, decimal_places=6)
    net_worth_usd = models.DecimalField(max_digits=18, decimal_places=6)
    computed_at = models.DateTimeField()

    class Meta:
        db_table = "monthly_snapshots"
        unique_together = [("user_id", "year", "month")]

    def __str__(self) -> str:
        return f"MonthlySnapshot({self.year}-{self.month:02d}, user={self.user_id})"


# BL3 — Reference market rates fetched from external APIs


class MarketRateModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.CharField(max_length=20)  # "bcv" or "binance"
    currency_pair = models.CharField(max_length=20)  # e.g. "USD/VES", "EUR/VES"
    rate = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    fetched_at = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=20, default="success")
    error = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "market_rates"
        indexes = [
            models.Index(fields=["source", "currency_pair", "fetched_at"]),
        ]

    def __str__(self) -> str:
        return f"MarketRate({self.source}, {self.currency_pair}={self.rate})"


# BL2 — Debt tracking


class DebtModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    creditor = models.CharField(max_length=255)
    type = models.CharField(max_length=20)
    currency = models.CharField(max_length=10)
    original_amount = models.DecimalField(max_digits=15, decimal_places=2)
    outstanding_balance = models.DecimalField(max_digits=15, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=7, decimal_places=4, default=0)
    description = models.TextField(blank=True, default="")
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, default="active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "debts"
        constraints = [
            models.CheckConstraint(
                condition=Q(currency__in=["VES", "USD", "USDT"]),
                name="debt_currency_supported",
            ),
        ]
        indexes = [
            models.Index(fields=["user_id", "status"]),
        ]

    def __str__(self) -> str:
        return f"Debt({self.creditor}, {self.outstanding_balance} {self.currency})"


class DebtPaymentModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    debt = models.ForeignKey(DebtModel, on_delete=models.CASCADE, related_name="payments")
    user_id = models.UUIDField(db_index=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    payment_date = models.DateField()
    note = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "debt_payments"
        indexes = [
            models.Index(fields=["debt_id", "payment_date"]),
        ]

    def __str__(self) -> str:
        return f"DebtPayment(debt={self.debt_id}, amount={self.amount})"
