"""In-memory repository implementations for unit testing.

These satisfy the domain repository interfaces without touching
the database, so use cases can be tested in complete isolation.
"""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from domain.entities.finance import (
    Debt,
    DebtPayment,
    DebtStatus,
    Expense,
    Invoice,
    MarketRate,
    RateSource,
    SavingsDeposit,
    SavingsEntryType,
)
from domain.entities.notifications import Notification
from domain.repositories.finance import (
    DebtPaymentRepository,
    DebtRepository,
    ExpenseRepository,
    InvoiceRepository,
    MarketRateRepository,
    SavingsDepositRepository,
)
from domain.repositories.notifications import NotificationRepository


class InMemorySavingsDepositRepository(SavingsDepositRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, SavingsDeposit] = {}

    def get_by_id(self, deposit_id: UUID) -> SavingsDeposit | None:
        return self._store.get(deposit_id)

    def save(self, deposit: SavingsDeposit) -> None:
        self._store[deposit.id] = deposit

    def delete(self, deposit_id: UUID) -> None:
        self._store.pop(deposit_id, None)

    def list_by_goal(self, goal_id: UUID) -> list[SavingsDeposit]:
        return [d for d in self._store.values() if d.goal_id == goal_id]

    def get_monthly_savings_usd(self, user_id: UUID, year: int, month: int) -> "Decimal":
        from decimal import Decimal

        return sum(
            (
                (d.amount_usd if d.amount_usd is not None else d.amount)
                * (-1 if d.entry_type is SavingsEntryType.WITHDRAWAL else 1)
                for d in self._store.values()
                if d.user_id == user_id and d.date.year == year and d.date.month == month
            ),
            Decimal("0"),
        )

    def get_savings_usd_between_dates(self, user_id: UUID, start: date, end: date) -> "Decimal":
        from decimal import Decimal

        return sum(
            (
                (d.amount_usd if d.amount_usd is not None else d.amount)
                * (-1 if d.entry_type is SavingsEntryType.WITHDRAWAL else 1)
                for d in self._store.values()
                if d.user_id == user_id and start <= d.date <= end
            ),
            Decimal("0"),
        )

    def get_total_deposited_usd(self, goal_id: UUID) -> "Decimal":
        from decimal import Decimal

        return sum(
            (
                (d.amount_usd if d.amount_usd is not None else d.amount)
                * (-1 if d.entry_type is SavingsEntryType.WITHDRAWAL else 1)
                for d in self._store.values()
                if d.goal_id == goal_id
            ),
            Decimal("0"),
        )

    def get_monthly_deposits_by_goal(
        self, user_id: UUID, year: int, month: int
    ) -> list[tuple[UUID, "Decimal"]]:
        from collections import defaultdict
        from decimal import Decimal

        totals: dict[UUID, Decimal] = defaultdict(Decimal)
        for d in self._store.values():
            if d.user_id == user_id and d.date.year == year and d.date.month == month:
                amount = d.amount_usd if d.amount_usd is not None else d.amount
                totals[d.goal_id] += amount * (
                    -1 if d.entry_type is SavingsEntryType.WITHDRAWAL else 1
                )
        return list(totals.items())


class InMemoryInvoiceRepository(InvoiceRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, Invoice] = {}

    def get_by_id(self, invoice_id: UUID) -> Invoice | None:
        return self._store.get(invoice_id)

    def save(self, invoice: Invoice) -> None:
        self._store[invoice.id] = invoice

    def list_by_user(self, user_id: UUID) -> list[Invoice]:
        return [i for i in self._store.values() if i.user_id == user_id]

    def list_unpaid(self) -> list[Invoice]:
        return [i for i in self._store.values() if not i.is_paid]

    def list_unpaid_by_user(self, user_id: UUID) -> list[Invoice]:
        return sorted(
            [i for i in self._store.values() if not i.is_paid and i.user_id == user_id],
            key=lambda x: x.due_date,
        )

    def list_all(self) -> list[Invoice]:
        return list(self._store.values())


class InMemoryExpenseRepository(ExpenseRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, Expense] = {}

    def get_by_id(self, expense_id: UUID) -> Expense | None:
        return self._store.get(expense_id)

    def save(self, expense: Expense) -> None:
        self._store[expense.id] = expense

    def list_by_period(self, year: int, month: int) -> list[Expense]:
        return [e for e in self._store.values() if e.date.year == year and e.date.month == month]

    def list_by_category(self, category: str) -> list[Expense]:
        return [e for e in self._store.values() if e.category == category]

    def list_between_dates(self, start: date, end: date) -> list[Expense]:
        return [e for e in self._store.values() if start <= e.date <= end]


class InMemoryMarketRateRepository(MarketRateRepository):
    """BL3 — In-memory fake for unit tests."""

    def __init__(self) -> None:
        self._store: list[MarketRate] = []

    def save(self, rate: MarketRate) -> None:
        self._store.append(rate)

    def get_latest(self, source: RateSource, currency_pair: str) -> MarketRate | None:
        matches = [
            r for r in self._store if r.source == source and r.currency_pair == currency_pair
        ]
        return max(matches, key=lambda r: r.fetched_at) if matches else None

    def list_latest_all(self) -> list[MarketRate]:
        seen: dict[tuple, MarketRate] = {}
        for rate in self._store:
            key = (rate.source, rate.currency_pair)
            if key not in seen or rate.fetched_at > seen[key].fetched_at:
                seen[key] = rate
        return list(seen.values())

    def delete_older_than(self, cutoff: datetime) -> int:
        before = len(self._store)
        self._store = [r for r in self._store if r.fetched_at >= cutoff]
        return before - len(self._store)


class InMemoryNotificationRepository(NotificationRepository):
    """BL1 — In-memory fake for unit tests."""

    def __init__(self) -> None:
        self._store: dict[UUID, Notification] = {}

    def save(self, notification: Notification) -> None:
        self._store[notification.id] = notification

    def get_by_id(self, notification_id: UUID) -> Notification | None:
        return self._store.get(notification_id)

    def list_by_user(self, user_id: UUID) -> list[Notification]:
        return [n for n in self._store.values() if n.user_id == user_id]

    def mark_as_read(self, notification_id: UUID) -> None:
        n = self._store.get(notification_id)
        if n:
            self._store[notification_id] = n.model_copy(update={"is_read": True})

    def mark_all_as_read(self, user_id: UUID) -> None:
        for nid, n in self._store.items():
            if n.user_id == user_id:
                self._store[nid] = n.model_copy(update={"is_read": True})

    def delete_older_than(self, cutoff: datetime) -> int:
        before = len(self._store)
        self._store = {k: v for k, v in self._store.items() if v.created_at >= cutoff}
        return before - len(self._store)

    def get_unread_count(self, user_id: UUID) -> int:
        return sum(1 for n in self._store.values() if n.user_id == user_id and not n.is_read)


class InMemoryDebtRepository(DebtRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, Debt] = {}

    def save(self, debt: Debt) -> Debt:
        self._store[debt.id] = debt
        return debt

    def get_by_id(self, debt_id: UUID) -> Debt | None:
        return self._store.get(debt_id)

    def list_by_user(self, user_id: UUID) -> list[Debt]:
        return [d for d in self._store.values() if d.user_id == user_id]

    def list_active_by_user(self, user_id: UUID) -> list[Debt]:
        return [
            d
            for d in self._store.values()
            if d.user_id == user_id and d.status == DebtStatus.ACTIVE
        ]

    def delete(self, debt_id: UUID) -> None:
        self._store.pop(debt_id, None)


class InMemoryDebtPaymentRepository(DebtPaymentRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, DebtPayment] = {}

    def save(self, payment: DebtPayment) -> DebtPayment:
        self._store[payment.id] = payment
        return payment

    def get_by_id(self, payment_id: UUID) -> DebtPayment | None:
        return self._store.get(payment_id)

    def list_by_debt(self, debt_id: UUID) -> list[DebtPayment]:
        return [p for p in self._store.values() if p.debt_id == debt_id]

    def delete(self, payment_id: UUID) -> None:
        self._store.pop(payment_id, None)
