from uuid import UUID


class AccountAlreadyExistsError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"Ya tienes una cuenta llamada '{name}'.")
        self.name = name


class AccountNotFoundError(Exception):
    def __init__(self, account_id: UUID | None = None) -> None:
        msg = (
            f"No se encontró la cuenta '{account_id}'."
            if account_id
            else "No se encontró la cuenta."
        )
        super().__init__(msg)


class TransactionNotFoundError(Exception):
    def __init__(self, transaction_id: UUID | None = None) -> None:
        msg = (
            f"No se encontró el movimiento '{transaction_id}'."
            if transaction_id
            else "No se encontró el movimiento."
        )
        super().__init__(msg)


class AccountAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("Esta cuenta no te pertenece.")


class UnauthorizedEditError(Exception):
    def __init__(self) -> None:
        super().__init__("No tienes permiso para editar este movimiento.")


class InvoiceNotFoundError(Exception):
    def __init__(self, invoice_id: UUID) -> None:
        super().__init__(f"No se encontró la factura {invoice_id}")
        self.invoice_id = invoice_id


class InvoiceAlreadyPaidError(Exception):
    def __init__(self, invoice_id: UUID) -> None:
        super().__init__(f"La factura {invoice_id} ya está pagada")
        self.invoice_id = invoice_id


class InvoiceAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("Esta factura no te pertenece.")


class ExpenseCategoryNotFoundError(Exception):
    def __init__(self, category_id: UUID | None = None, category_name: str | None = None) -> None:
        if category_name:
            msg = f"No se encontró la categoría '{category_name}'."
        elif category_id:
            msg = f"No se encontró la categoría '{category_id}'."
        else:
            msg = "No se encontró la categoría del gasto."
        super().__init__(msg)


class ExpenseCategoryAlreadyExistsError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"Ya tienes una categoría llamada '{name}'.")
        self.name = name


class ExpenseCategoryInUseError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "No se puede eliminar la categoría porque tiene subcategorías o movimientos asociados."
        )


class InvalidExchangeMathError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "Los montos y la tasa del intercambio no coinciden. "
            "El monto recibido debe coincidir con el enviado multiplicado por la tasa (margen del 1%)."
        )


class InvalidCurrencyExchangeError(Exception):
    def __init__(self) -> None:
        super().__init__("Los intercambios requieren monedas diferentes y montos positivos.")


class ExchangePairIntegrityError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "El intercambio está incompleto o no puede editarse como un movimiento individual."
        )


class InsufficientAccountFundsError(Exception):
    def __init__(self, currency: str) -> None:
        super().__init__(f"La cuenta de origen no tiene suficientes fondos en {currency}.")


class MissingMarketRateError(Exception):
    def __init__(self, currency_pair: str) -> None:
        super().__init__(
            f"No hay una tasa registrada para {currency_pair}. No se guardó el movimiento."
        )
        self.currency_pair = currency_pair


class InvalidMoneyAmountError(Exception):
    def __init__(self) -> None:
        super().__init__("Los montos no pueden ser negativos.")


class BudgetFundingNotFoundError(Exception):
    def __init__(self, allocation_id: UUID | None = None) -> None:
        message = (
            f"No se encontró el aporte '{allocation_id}'."
            if allocation_id
            else "No se encontró el aporte al presupuesto."
        )
        super().__init__(message)


class InvalidDateRangeError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class UnsupportedOperationalCurrencyError(Exception):
    def __init__(self, currency: str) -> None:
        super().__init__(f"Moneda no admitida: {currency}")


class InvalidEditionCredentialsError(Exception):
    def __init__(self) -> None:
        super().__init__("Credenciales incorrectas. No se autorizó la edición del movimiento.")


class SavingsDepositCurrencyError(Exception):
    def __init__(self) -> None:
        super().__init__("Los aportes a ahorros deben usar VES, USD o USDT.")


class SavingsGoalNotFoundError(Exception):
    def __init__(self, goal_id: UUID | None = None) -> None:
        msg = (
            f"No se encontró la meta de ahorro '{goal_id}'."
            if goal_id
            else "No se encontró la meta de ahorro."
        )
        super().__init__(msg)


class SavingsGoalInsufficientFundsError(Exception):
    def __init__(self) -> None:
        super().__init__("La meta de ahorro no tiene fondos suficientes.")


class SavingsGoalNotCompletedError(Exception):
    def __init__(self) -> None:
        super().__init__("La meta de ahorro debe estar completada antes de marcarla como gastada.")


class DuplicateBaseSalaryError(Exception):
    def __init__(self, year: int, month: int) -> None:
        super().__init__(
            f"Ya existe un sueldo base para {year}-{month:02d}. "
            "Solo se permite un sueldo base por período."
        )


class AccountHasTransactionsError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "No se puede eliminar una cuenta con movimientos asociados. "
            "Primero elimina sus movimientos."
        )


class TransactionReversalNotSupportedError(Exception):
    def __init__(self) -> None:
        super().__init__("No se puede revertir este tipo de movimiento.")


# --- Budget ---


class BudgetPlanNotFoundError(Exception):
    def __init__(self, year: int | None = None, month: int | None = None) -> None:
        if year and month:
            msg = f"No se encontró un presupuesto para {year}-{month:02d}."
        else:
            msg = "No se encontró el presupuesto."
        super().__init__(msg)


class BudgetPlanAlreadyExistsError(Exception):
    def __init__(self, year: int, month: int) -> None:
        super().__init__(
            f"Ya existe un presupuesto para {year}-{month:02d}. "
            "Abre el presupuesto existente para revisarlo."
        )


class InvalidBudgetPeriodError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "Selecciona primera quincena (días 1–15) o segunda quincena (día 16 al fin de mes)."
        )


class InvalidBudgetFundingReferenceError(Exception):
    def __init__(self) -> None:
        super().__init__("La referencia de fondos debe incluir año y mes.")


class BudgetPlanDateMismatchError(Exception):
    def __init__(self) -> None:
        super().__init__("El presupuesto seleccionado no incluye la fecha del gasto.")


class BudgetPlanClosedError(Exception):
    def __init__(self) -> None:
        super().__init__("No se puede modificar un presupuesto cuyo período ya terminó.")


class BudgetPlanAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("Este presupuesto no te pertenece.")


class BudgetPlanHasTransactionsError(Exception):
    def __init__(self) -> None:
        super().__init__("No se puede eliminar un presupuesto que ya tiene movimientos registrados.")


class PlannedItemNotFoundError(Exception):
    def __init__(self) -> None:
        super().__init__("No se encontró el gasto previsto.")


class PlannedItemAlreadyExistsError(Exception):
    def __init__(self) -> None:
        super().__init__("El presupuesto destino ya tiene un gasto para esa categoría.")


class PlannedItemAlreadyUsedError(Exception):
    def __init__(self) -> None:
        super().__init__("No se puede eliminar una partida que ya tiene un gasto registrado.")


class NoPreviousBudgetPlanError(Exception):
    def __init__(self, year: int, month: int) -> None:
        super().__init__(
            f"No hay presupuesto para el mes anterior a {year}-{month:02d}. "
            "Primero crea el presupuesto del mes anterior."
        )


class SavingsDepositNotFoundError(Exception):
    def __init__(self, deposit_id: UUID | None = None) -> None:
        msg = (
            f"No se encontró el aporte '{deposit_id}'."
            if deposit_id
            else "No se encontró el aporte de ahorro."
        )
        super().__init__(msg)


class SavingsDepositAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("Este aporte no te pertenece.")


class RecurringTransactionNotFoundError(Exception):
    def __init__(self, rt_id: UUID | None = None) -> None:
        msg = (
            f"No se encontró el movimiento recurrente '{rt_id}'."
            if rt_id
            else "No se encontró el movimiento recurrente."
        )
        super().__init__(msg)


class RecurringTransactionAccessForbiddenError(Exception):
    def __init__(self) -> None:
        super().__init__("Este movimiento recurrente no te pertenece.")


# BL2 — Debt exceptions


class DebtNotFoundError(Exception):
    def __init__(self, debt_id: UUID | None = None) -> None:
        msg = f"No se encontró la deuda '{debt_id}'." if debt_id else "No se encontró la deuda."
        super().__init__(msg)


class DebtPaymentNotFoundError(Exception):
    def __init__(self, payment_id: UUID | None = None) -> None:
        msg = (
            f"No se encontró el pago '{payment_id}'."
            if payment_id
            else "No se encontró el pago de deuda."
        )
        super().__init__(msg)


class DebtAlreadyPaidError(Exception):
    def __init__(self, debt_id: UUID | None = None) -> None:
        msg = f"La deuda '{debt_id}' ya está pagada." if debt_id else "La deuda ya está pagada."
        super().__init__(msg)


class DebtPaymentExceedsBalanceError(Exception):
    def __init__(self) -> None:
        super().__init__("El pago supera el saldo pendiente.")


class DebtNotOwnedByUserError(Exception):
    def __init__(self) -> None:
        super().__init__("Esta deuda no te pertenece.")
