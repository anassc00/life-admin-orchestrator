from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.dtos.finance import EditTransactionCommand, TransactionEditedResponse
from application.use_cases.finance.edit_transaction import EditTransactionUseCase
from domain.entities.finance import ConversionSource, Transaction, TransactionType
from domain.entities.user import User
from domain.exceptions.finance import (
    ExchangePairIntegrityError,
    InvalidEditionCredentialsError,
    TransactionNotFoundError,
    UnauthorizedEditError,
)
from domain.repositories.finance import TransactionRepository
from domain.repositories.user import PasswordHasher, UserRepository


class TestEditTransactionPersistence:
    def setup_method(self):
        self.transaction_repo = MagicMock(spec=TransactionRepository)
        self.user_repo = MagicMock(spec=UserRepository)
        self.password_hasher = MagicMock(spec=PasswordHasher)
        self.sut = EditTransactionUseCase(
            transaction_repo=self.transaction_repo,
            user_repo=self.user_repo,
            password_hasher=self.password_hasher,
        )
        self.user_id = uuid4()
        self.transaction_id = uuid4()
        self.account_id = uuid4()
        self.tx = Transaction(
            id=self.transaction_id,
            user_id=self.user_id,
            account_id=self.account_id,
            type=TransactionType.EXPENSE,
            amount=Decimal("100.00"),
            currency="USD",
            exchange_rate=Decimal("1.0"),
            date=date(2025, 1, 15),
            notes="Old notes",
            description="Old description",
            category_id=None,
        )
        self.transaction_repo.get_by_id.return_value = self.tx
        self.user = User(
            id=self.user_id,
            first_name="Test",
            last_name="User",
            email="test@example.com",
            hashed_password="hashed_secret",
            is_admin=False,
        )
        self.user_repo.get_by_id.return_value = self.user
        self.password_hasher.verify.return_value = True

    def test_should_update_notes_when_credentials_are_valid(self):
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="correct_password",
            notes="Updated notes",
        )

        result = self.sut.execute(command)

        assert isinstance(result, TransactionEditedResponse)
        assert result.notes == "Updated notes"
        self.transaction_repo.save.assert_called_once()

    def test_exchange_edit_updates_both_legs_atomically_and_propagates_date(self):
        related_id = uuid4()
        out = Transaction(
            id=self.transaction_id,
            user_id=self.user_id,
            account_id=self.account_id,
            type=TransactionType.EXCHANGE_OUT,
            amount=Decimal("100"),
            currency="USD",
            exchange_rate=Decimal("36"),
            date=date(2025, 1, 15),
            related_transaction_id=related_id,
        )
        incoming = Transaction(
            id=related_id,
            user_id=self.user_id,
            account_id=uuid4(),
            type=TransactionType.EXCHANGE_IN,
            amount=Decimal("3600"),
            currency="VES",
            exchange_rate=Decimal("0.0277777778"),
            date=date(2025, 1, 15),
            related_transaction_id=self.transaction_id,
        )
        self.transaction_repo.get_by_id.side_effect = [out, incoming]
        result = self.sut.execute(
            EditTransactionCommand(
                transaction_id=self.transaction_id,
                user_id=self.user_id,
                password="correct_password",
                amount=Decimal("120"),
                date="2025-02-20",
            )
        )

        assert result.amount == Decimal("120")
        self.transaction_repo.save_exchange_pair.assert_called_once()
        saved_out, saved_in = self.transaction_repo.save_exchange_pair.call_args.args
        assert saved_out.amount == Decimal("120")
        assert saved_in.amount == Decimal("4320")
        assert saved_out.date == saved_in.date == date(2025, 2, 20)

    def test_exchange_edit_rejects_a_missing_pair(self):
        out = self.tx.model_copy(
            update={
                "type": TransactionType.EXCHANGE_OUT,
                "related_transaction_id": uuid4(),
            }
        )
        self.transaction_repo.get_by_id.side_effect = [out, None]
        with pytest.raises(ExchangePairIntegrityError):
            self.sut.execute(
                EditTransactionCommand(
                    transaction_id=self.transaction_id,
                    user_id=self.user_id,
                    password="correct_password",
                    amount=Decimal("120"),
                )
            )

    def test_should_update_amount_when_provided(self):
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="correct_password",
            amount=Decimal("250.00"),
        )

        result = self.sut.execute(command)

        assert result.amount == Decimal("250.00")
        saved_tx = self.transaction_repo.save.call_args[0][0]
        assert saved_tx.amount == Decimal("250.00")

    def test_recomputes_usd_snapshot_when_production_normalizer_is_configured(self):
        normalizer = MagicMock()
        normalizer.execute.return_value = SimpleNamespace(
            amount_usd=Decimal("250.00"),
            rate_to_usd=Decimal("1"),
            source=ConversionSource.FIXED_PARITY,
            observed_at=None,
        )
        sut = EditTransactionUseCase(
            transaction_repo=self.transaction_repo,
            user_repo=self.user_repo,
            password_hasher=self.password_hasher,
            money_normalizer=normalizer,
        )

        sut.execute(
            EditTransactionCommand(
                transaction_id=self.transaction_id,
                user_id=self.user_id,
                password="correct_password",
                amount=Decimal("250.00"),
            )
        )

        saved_tx = self.transaction_repo.save.call_args[0][0]
        assert saved_tx.amount_usd == Decimal("250.00")
        assert saved_tx.conversion_source is ConversionSource.FIXED_PARITY
        normalizer.execute.assert_called_once()

    def test_should_update_date_when_provided(self):
        new_date = date(2025, 2, 20)
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="correct_password",
            date="2025-02-20",
        )

        result = self.sut.execute(command)

        assert result.date == new_date
        saved_tx = self.transaction_repo.save.call_args[0][0]
        assert saved_tx.date == new_date

    def test_should_update_description_when_provided(self):
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="correct_password",
            description="Updated description",
        )

        result = self.sut.execute(command)

        assert result.description == "Updated description"
        saved_tx = self.transaction_repo.save.call_args[0][0]
        assert saved_tx.description == "Updated description"

    def test_should_update_exchange_rate_when_provided(self):
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="correct_password",
            exchange_rate=Decimal("36.5"),
        )

        result = self.sut.execute(command)

        assert result.exchange_rate == Decimal("36.5")
        saved_tx = self.transaction_repo.save.call_args[0][0]
        assert saved_tx.exchange_rate == Decimal("36.5")

    def test_should_update_multiple_fields_at_once(self):
        new_date = date(2025, 3, 10)
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="correct_password",
            amount=Decimal("500.00"),
            date="2025-03-10",
            description="New description",
            notes="New notes",
            exchange_rate=Decimal("40.0"),
        )

        result = self.sut.execute(command)

        assert result.amount == Decimal("500.00")
        assert result.date == new_date
        assert result.description == "New description"
        assert result.notes == "New notes"
        assert result.exchange_rate == Decimal("40.0")

    def test_should_preserve_unchanged_fields(self):
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="correct_password",
            notes="Only updating notes",
        )

        result = self.sut.execute(command)

        # Only notes should change
        assert result.notes == "Only updating notes"
        # Other fields should remain the same
        assert result.amount == Decimal("100.00")
        assert result.date == date(2025, 1, 15)
        assert result.description == "Old description"

    def test_should_raise_not_found_when_transaction_does_not_exist(self):
        self.transaction_repo.get_by_id.return_value = None
        command = EditTransactionCommand(
            transaction_id=uuid4(),
            user_id=self.user_id,
            password="password",
        )

        with pytest.raises(TransactionNotFoundError):
            self.sut.execute(command)

    def test_should_raise_unauthorized_when_user_does_not_own_transaction(self):
        other_user_id = uuid4()
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=other_user_id,
            password="password",
        )

        with pytest.raises(UnauthorizedEditError):
            self.sut.execute(command)

    def test_should_raise_invalid_credentials_when_password_is_wrong(self):
        self.password_hasher.verify.return_value = False
        command = EditTransactionCommand(
            transaction_id=self.transaction_id,
            user_id=self.user_id,
            password="wrong_password",
        )

        with pytest.raises(InvalidEditionCredentialsError):
            self.sut.execute(command)
