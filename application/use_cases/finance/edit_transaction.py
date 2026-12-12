from datetime import date
from decimal import Decimal

from application.dtos.finance import (
    EditTransactionCommand,
    NormalizeMoneyToUsdCommand,
    TransactionEditedResponse,
)
from application.use_cases.finance.normalize_money_to_usd import NormalizeMoneyToUsdUseCase
from domain.entities.finance import PlannedItem, TransactionType
from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    AccountNotFoundError,
    BudgetPlanNotFoundError,
    ExchangePairIntegrityError,
    InvalidEditionCredentialsError,
    PlannedItemNotFoundError,
    TransactionNotFoundError,
    UnauthorizedEditError,
)
from domain.repositories.finance import (
    AccountRepository,
    BudgetPlanRepository,
    TransactionRepository,
)
from domain.repositories.user import PasswordHasher, UserRepository

_EXCHANGE_TYPES = {TransactionType.EXCHANGE_IN, TransactionType.EXCHANGE_OUT}


class EditTransactionUseCase:
    def __init__(
        self,
        transaction_repo: TransactionRepository,
        user_repo: UserRepository,
        password_hasher: PasswordHasher,
        account_repo: AccountRepository | None = None,
        money_normalizer: NormalizeMoneyToUsdUseCase | None = None,
        budget_plan_repo: BudgetPlanRepository | None = None,
    ) -> None:
        self._transaction_repo = transaction_repo
        self._user_repo = user_repo
        self._password_hasher = password_hasher
        self._account_repo = account_repo
        self._money_normalizer = money_normalizer
        self._budget_plan_repo = budget_plan_repo

    def execute(self, command: EditTransactionCommand) -> TransactionEditedResponse:
        tx = self._transaction_repo.get_by_id(command.transaction_id)
        if tx is None:
            raise TransactionNotFoundError(command.transaction_id)

        if tx.user_id != command.user_id:
            raise UnauthorizedEditError()

        user = self._user_repo.get_by_id(command.user_id)
        if user is None or not self._password_hasher.verify(command.password, user.hashed_password):
            raise InvalidEditionCredentialsError()

        # Validate the new account when provided
        if command.account_id is not None and self._account_repo is not None:
            account = self._account_repo.get_by_id(command.account_id)
            if account is None:
                raise AccountNotFoundError(command.account_id)
            if account.user_id != command.user_id:
                raise AccountAccessForbiddenError()

        update_fields: dict[str, object] = {}
        if "notes" in command.model_fields_set:
            update_fields["notes"] = command.notes
        if command.account_id is not None:
            update_fields["account_id"] = command.account_id
        if command.amount is not None:
            update_fields["amount"] = command.amount
        if command.currency is not None:
            update_fields["currency"] = command.currency
        if command.date is not None:
            update_fields["date"] = (
                date.fromisoformat(command.date) if isinstance(command.date, str) else command.date
            )
        if command.description is not None:
            update_fields["description"] = command.description
        if command.exchange_rate is not None and self._money_normalizer is None:
            update_fields["exchange_rate"] = command.exchange_rate
        if command.category_id is not None:
            update_fields["category_id"] = command.category_id
        if "budget_plan_id" in command.model_fields_set:
            if tx.type not in {TransactionType.EXPENSE, TransactionType.INCOME}:
                raise ExchangePairIntegrityError("Solo ingresos y gastos pueden tener un período asignado.")
            if command.budget_plan_id is not None and self._budget_plan_repo is not None:
                plan = self._budget_plan_repo.get_by_id(command.budget_plan_id)
                if plan is None:
                    raise BudgetPlanNotFoundError()
                if plan.user_id != command.user_id:
                    raise AccountAccessForbiddenError()
            update_fields["budget_plan_id"] = command.budget_plan_id
            if command.budget_plan_id is None and "planned_item_id" not in command.model_fields_set:
                update_fields["planned_item_id"] = None
            elif (
                command.budget_plan_id is not None
                and self._budget_plan_repo is not None
                and (
                    "planned_item_id" not in command.model_fields_set
                    or command.planned_item_id is None
                )
            ):
                effective_notes = command.notes if "notes" in command.model_fields_set else (tx.notes or tx.description)
                planned_item = next(
                    (
                        item
                        for item in self._budget_plan_repo.list_planned_items(command.budget_plan_id)
                        if item.category_id == tx.category_id
                        and _normalize_note(item.notes) == _normalize_note(effective_notes)
                    ),
                    None,
                )
                if planned_item is None:
                    planned_item = PlannedItem(
                        plan_id=command.budget_plan_id,
                        category_id=tx.category_id,
                        planned_amount_usd=Decimal("0"),
                        notes=effective_notes,
                    )
                    self._budget_plan_repo.save_planned_items([planned_item])
                update_fields["planned_item_id"] = planned_item.id

        if (
            "planned_item_id" in command.model_fields_set
            and command.planned_item_id is None
            and command.budget_plan_id is None
        ):
            update_fields["planned_item_id"] = None

        if "planned_item_id" in command.model_fields_set and command.planned_item_id is not None:
            plan_id = command.budget_plan_id if "budget_plan_id" in command.model_fields_set else tx.budget_plan_id
            if plan_id is None or self._budget_plan_repo is None:
                raise PlannedItemNotFoundError()
            planned_item = next(
                (item for item in self._budget_plan_repo.list_planned_items(plan_id) if item.id == command.planned_item_id),
                None,
            )
            effective_notes = (
                command.notes
                if "notes" in command.model_fields_set
                else (tx.notes or tx.description)
            )
            if planned_item is None or planned_item.category_id != tx.category_id:
                raise PlannedItemNotFoundError()
            if _normalize_note(planned_item.notes) != _normalize_note(effective_notes):
                raise PlannedItemNotFoundError()
            update_fields["planned_item_id"] = command.planned_item_id

        updated_tx = tx.model_copy(update=update_fields)

        related = None
        if tx.type in _EXCHANGE_TYPES:
            if tx.related_transaction_id is None:
                raise ExchangePairIntegrityError()
            if command.account_id is not None or command.currency is not None:
                raise ExchangePairIntegrityError()
            related = self._transaction_repo.get_by_id(tx.related_transaction_id)
            if (
                related is None
                or related.related_transaction_id != tx.id
                or related.user_id != tx.user_id
                or related.type == tx.type
            ):
                raise ExchangePairIntegrityError()

        # A new edit must never leave an old USD snapshot attached to a new
        # amount/currency. In the production DI path the normalizer resolves
        # the latest BCV/fixed-parity conversion; the optional legacy path
        # keeps existing callers compatible with manual historical edits.
        if (
            self._money_normalizer is not None
            and tx.type not in _EXCHANGE_TYPES
            and (command.amount is not None or command.currency is not None)
        ):
            conversion = self._money_normalizer.execute(
                NormalizeMoneyToUsdCommand(
                    amount=updated_tx.amount,
                    currency=updated_tx.currency,
                )
            )
            updated_tx = updated_tx.model_copy(
                update={
                    "exchange_rate": (
                        Decimal("1") / conversion.rate_to_usd
                        if conversion.rate_to_usd
                        else Decimal("1")
                    ),
                    "amount_usd": conversion.amount_usd,
                    "conversion_source": conversion.source,
                    "conversion_observed_at": conversion.observed_at,
                }
            )
        # Cascade to the paired exchange transaction when amount or rate changes.
        # Currency is intentionally NOT cascaded: each side of an exchange pair
        # holds a different currency by design.
        amount_changed = command.amount is not None
        rate_changed = command.exchange_rate is not None and self._money_normalizer is None
        if (
            tx.type in _EXCHANGE_TYPES
            and tx.related_transaction_id is not None
            and (amount_changed or rate_changed)
        ):
            new_amount = Decimal(str(updated_tx.amount))
            new_rate = Decimal(str(updated_tx.exchange_rate))

            if tx.type == TransactionType.EXCHANGE_OUT:
                # OUT changed → recalculate IN amount: amount_in = amount_out * rate
                related_updates: dict[str, object] = {
                    "amount": new_amount * new_rate,
                    "exchange_rate": Decimal("1") / new_rate if new_rate else Decimal("0"),
                }
            else:
                # IN changed → recalculate OUT amount: amount_out = amount_in / rate
                related_updates = {
                    "amount": new_amount / new_rate if new_rate else related.amount,
                    "exchange_rate": Decimal("1") / new_rate if new_rate else Decimal("0"),
                }
            related = related.model_copy(
                update={**related_updates, "date": updated_tx.date, "notes": updated_tx.notes}
            )

        if related is not None:
            self._transaction_repo.save_exchange_pair(
                updated_tx if updated_tx.type is TransactionType.EXCHANGE_OUT else related,
                related if updated_tx.type is TransactionType.EXCHANGE_OUT else updated_tx,
            )
        else:
            self._transaction_repo.save(updated_tx)

        return TransactionEditedResponse(
            transaction_id=updated_tx.id,
            account_id=updated_tx.account_id,
            amount=updated_tx.amount,
            currency=updated_tx.currency,
            date=updated_tx.date,
            description=updated_tx.description,
            exchange_rate=updated_tx.exchange_rate,
            notes=updated_tx.notes,
            budget_plan_id=updated_tx.budget_plan_id,
            planned_item_id=updated_tx.planned_item_id,
        )


def _normalize_note(note: str | None) -> str:
    return " ".join((note or "").strip().casefold().split())
