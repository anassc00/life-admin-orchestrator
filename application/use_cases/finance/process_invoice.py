from collections.abc import Callable, Iterator
from contextlib import nullcontext
from decimal import Decimal

from application.dtos.finance import (
    InvoiceProcessedResponse,
    NormalizeMoneyToUsdCommand,
    ProcessInvoiceCommand,
)
from application.use_cases.finance.normalize_money_to_usd import NormalizeMoneyToUsdUseCase
from domain.entities.finance import Currency, Transaction, TransactionType
from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    AccountNotFoundError,
    InvoiceAccessForbiddenError,
    InvoiceAlreadyPaidError,
    InvoiceNotFoundError,
)
from domain.repositories.finance import AccountRepository, InvoiceRepository, TransactionRepository


class ProcessInvoiceUseCase:
    def __init__(
        self,
        invoice_repo: InvoiceRepository,
        transaction_repo: TransactionRepository | None = None,
        account_repo: AccountRepository | None = None,
        money_normalizer: NormalizeMoneyToUsdUseCase | None = None,
        atomic_context: Callable[[], "Iterator[None]"] | None = None,
    ) -> None:
        self._repo = invoice_repo
        self._tx_repo = transaction_repo
        self._account_repo = account_repo
        self._money_normalizer = money_normalizer
        self._atomic = atomic_context if atomic_context is not None else nullcontext

    def execute(self, command: ProcessInvoiceCommand) -> InvoiceProcessedResponse:
        invoice = self._repo.get_by_id(command.invoice_id)
        if invoice is None:
            raise InvoiceNotFoundError(command.invoice_id)

        # S3: verify invoice belongs to the requesting user
        if invoice.user_id != command.user_id:
            raise InvoiceAccessForbiddenError()

        if invoice.is_paid:
            raise InvoiceAlreadyPaidError(command.invoice_id)

        # S4: verify account belongs to user before creating the expense transaction
        if command.account_id is not None and self._account_repo is not None:
            account = self._account_repo.get_by_id(command.account_id)
            if account is None:
                raise AccountNotFoundError(command.account_id)
            if account.user_id != command.user_id:
                raise AccountAccessForbiddenError()

        transaction_id = None
        paid_invoice = invoice.mark_as_paid()
        invoice_currency = Currency(invoice.currency)
        conversion = None
        if self._money_normalizer and invoice_currency in (
            Currency.VES,
            Currency.USD,
            Currency.USDT,
        ):
            conversion = self._money_normalizer.execute(
                NormalizeMoneyToUsdCommand(
                    amount=invoice.amount,
                    currency=invoice_currency,
                )
            )

        # Marking the invoice and creating its ledger expense must succeed or
        # fail together. Every supported currency receives the canonical USD snapshot.
        with self._atomic():
            self._repo.save(paid_invoice)
            if self._tx_repo is not None and command.account_id:
                tx = Transaction(
                    user_id=command.user_id,
                    account_id=command.account_id,
                    type=TransactionType.EXPENSE,
                    amount=invoice.amount,
                    currency=invoice_currency,
                    exchange_rate=(
                        Decimal("1") / conversion.rate_to_usd
                        if conversion and conversion.rate_to_usd
                        else command.exchange_rate
                    ),
                    amount_usd=conversion.amount_usd if conversion else None,
                    conversion_source=conversion.source if conversion else None,
                    conversion_observed_at=conversion.observed_at if conversion else None,
                    description=f"Invoice payment: {invoice.vendor}",
                    date=invoice.due_date,
                )
                self._tx_repo.save(tx)
                transaction_id = tx.id

        return InvoiceProcessedResponse(
            invoice_id=paid_invoice.id,
            status="paid",
            transaction_id=transaction_id,
        )
