from uuid import UUID


class AccountAlreadyExistsError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"An account named '{name}' already exists for this user.")
        self.name = name


class AccountNotFoundError(Exception):
    def __init__(self, account_id: UUID | None = None) -> None:
        msg = f"Account '{account_id}' not found." if account_id else "Account not found."
        super().__init__(msg)


class TransactionNotFoundError(Exception):
    def __init__(self, transaction_id: UUID | None = None) -> None:
        msg = (
            f"Transaction '{transaction_id}' not found."
            if transaction_id
            else "Transaction not found."
        )
        super().__init__(msg)


class AccountAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("This account does not belong to you.")


class UnauthorizedEditError(Exception):
    def __init__(self) -> None:
        super().__init__("You are not authorized to edit this transaction.")


class InvoiceNotFoundError(Exception):
    def __init__(self, invoice_id: UUID) -> None:
        super().__init__(f"Invoice {invoice_id} not found")
        self.invoice_id = invoice_id


class InvoiceAlreadyPaidError(Exception):
    def __init__(self, invoice_id: UUID) -> None:
        super().__init__(f"Invoice {invoice_id} is already paid")
        self.invoice_id = invoice_id


class InvoiceAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("This invoice does not belong to you.")


class ExpenseCategoryNotFoundError(Exception):
    def __init__(self, category_id: UUID | None = None, category_name: str | None = None) -> None:
        if category_name:
            msg = f"Expense category '{category_name}' not found."
        elif category_id:
            msg = f"Expense category '{category_id}' not found."
        else:
            msg = "Expense category not found."
        super().__init__(msg)


class ExpenseCategoryAlreadyExistsError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"An expense category named '{name}' already exists for this user.")
        self.name = name


class InvalidExchangeMathError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "The exchange amounts and rate are inconsistent. "
            "Expected: amount_in ≈ amount_out × exchange_rate (within 1%)."
        )


class InvalidEditionCredentialsError(Exception):
    def __init__(self) -> None:
        super().__init__("Invalid credentials. Transaction edit not authorized.")


class SavingsDepositCurrencyError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "Savings deposits must come from a USD or USDT account. VES accounts are not allowed."
        )


class SavingsGoalNotFoundError(Exception):
    def __init__(self, goal_id: UUID | None = None) -> None:
        msg = f"Savings goal '{goal_id}' not found." if goal_id else "Savings goal not found."
        super().__init__(msg)


class DuplicateBaseSalaryError(Exception):
    def __init__(self, year: int, month: int) -> None:
        super().__init__(
            f"A base salary income already exists for {year}-{month:02d}. "
            "Only one base salary per period is allowed."
        )


class AccountHasTransactionsError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "Cannot delete this account because it has associated transactions. "
            "Delete all transactions for this account first."
        )


class TransactionReversalNotSupportedError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "Only INCOME and EXPENSE transactions can be reversed. "
            "For exchange pairs, use delete and recreate."
        )


# --- Budget ---


class BudgetPlanNotFoundError(Exception):
    def __init__(self, year: int | None = None, month: int | None = None) -> None:
        if year and month:
            msg = f"Budget plan for {year}-{month:02d} not found."
        else:
            msg = "Budget plan not found."
        super().__init__(msg)


class BudgetPlanAlreadyExistsError(Exception):
    def __init__(self, year: int, month: int) -> None:
        super().__init__(
            f"A budget plan for {year}-{month:02d} already exists. "
            "Use PUT to update the existing plan."
        )


class BudgetPlanAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("This budget plan does not belong to you.")


class PlannedItemNotFoundError(Exception):
    def __init__(self) -> None:
        super().__init__("Planned item not found.")


class NoPreviousBudgetPlanError(Exception):
    def __init__(self, year: int, month: int) -> None:
        super().__init__(
            f"No budget plan found for the month prior to {year}-{month:02d}. "
            "Create the previous month's plan first."
        )


class SavingsDepositNotFoundError(Exception):
    def __init__(self, deposit_id: UUID | None = None) -> None:
        msg = (
            f"Savings deposit '{deposit_id}' not found."
            if deposit_id
            else "Savings deposit not found."
        )
        super().__init__(msg)


class SavingsDepositAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("This savings deposit does not belong to you.")


class RecurringTransactionNotFoundError(Exception):
    def __init__(self, rt_id: UUID | None = None) -> None:
        msg = (
            f"Recurring transaction '{rt_id}' not found."
            if rt_id
            else "Recurring transaction not found."
        )
        super().__init__(msg)


class RecurringTransactionAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("This recurring transaction does not belong to you.")


# BL2 — Debt exceptions


class DebtNotFoundError(Exception):
    def __init__(self, debt_id: UUID | None = None) -> None:
        msg = f"Debt '{debt_id}' not found." if debt_id else "Debt not found."
        super().__init__(msg)


class DebtPaymentNotFoundError(Exception):
    def __init__(self, payment_id: UUID | None = None) -> None:
        msg = f"Debt payment '{payment_id}' not found." if payment_id else "Debt payment not found."
        super().__init__(msg)


class DebtAlreadyPaidError(Exception):
    def __init__(self, debt_id: UUID | None = None) -> None:
        msg = (
            f"Debt '{debt_id}' is already fully paid." if debt_id else "Debt is already fully paid."
        )
        super().__init__(msg)


class DebtPaymentExceedsBalanceError(Exception):
    def __init__(self) -> None:
        super().__init__("Payment amount exceeds the outstanding balance.")


class DebtNotOwnedByUserError(Exception):
    def __init__(self) -> None:
        super().__init__("This debt does not belong to you.")
