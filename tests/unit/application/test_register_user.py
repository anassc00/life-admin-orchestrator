from uuid import UUID

import pytest
from pydantic import ValidationError

from application.dtos.user import RegisterUserCommand
from application.use_cases.users.register_user import RegisterUserUseCase
from domain.entities.user import User
from domain.exceptions.user import UserAlreadyExistsError
from domain.repositories.user import PasswordHasher, UserRepository


class InMemoryUserRepository(UserRepository):
    def __init__(self) -> None:
        self._by_email: dict[str, User] = {}
        self._by_id: dict[UUID, User] = {}

    def get_by_email(self, email: str) -> User | None:
        return self._by_email.get(email)

    def get_by_id(self, user_id: UUID) -> User | None:
        return self._by_id.get(user_id)

    def save(self, user: User) -> None:
        self._by_email[user.email] = user
        self._by_id[user.id] = user

    def email_taken_by_other(self, email: str, exclude_user_id: UUID) -> bool:
        u = self._by_email.get(email)
        return u is not None and u.id != exclude_user_id


class FakePasswordHasher(PasswordHasher):
    def hash(self, plain_password: str) -> str:
        return f"hashed:{plain_password}"

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        return hashed_password == f"hashed:{plain_password}"


@pytest.fixture
def repo() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


class TestRegisterUserUseCase:
    def test_registers_user_successfully(
        self, repo: InMemoryUserRepository, hasher: FakePasswordHasher
    ) -> None:
        uc = RegisterUserUseCase(user_repo=repo, password_hasher=hasher)
        command = RegisterUserCommand(
            alias="anita",
            email="ana@example.com",
            password="securepassword",
        )

        response = uc.execute(command)

        assert response.email == "ana@example.com"
        assert response.full_name == "anita"
        assert response.is_admin is False
        assert repo.get_by_email("ana@example.com") is not None

    def test_password_is_hashed_not_stored_in_plain(
        self, repo: InMemoryUserRepository, hasher: FakePasswordHasher
    ) -> None:
        uc = RegisterUserUseCase(user_repo=repo, password_hasher=hasher)
        uc.execute(
            RegisterUserCommand(
                alias="anita",
                email="ana@example.com",
                password="securepassword",
            )
        )

        persisted = repo.get_by_email("ana@example.com")
        assert persisted is not None
        assert persisted.hashed_password != "securepassword"
        assert persisted.hashed_password == "hashed:securepassword"

    def test_raises_when_email_already_exists(
        self, repo: InMemoryUserRepository, hasher: FakePasswordHasher
    ) -> None:
        uc = RegisterUserUseCase(user_repo=repo, password_hasher=hasher)
        command = RegisterUserCommand(
            alias="anita",
            email="ana@example.com",
            password="securepassword",
        )
        uc.execute(command)

        with pytest.raises(UserAlreadyExistsError):
            uc.execute(command)


@pytest.mark.parametrize("alias", ["", "   ", "a" * 151])
def test_rejects_invalid_alias(alias: str) -> None:
    with pytest.raises(ValidationError):
        RegisterUserCommand(alias=alias, email="ana@example.com", password="securepassword")


def test_trims_alias_and_keeps_existing_storage(
    repo: InMemoryUserRepository, hasher: FakePasswordHasher
) -> None:
    result = RegisterUserUseCase(repo, hasher).execute(
        RegisterUserCommand(alias="  anita  ", email="ana@example.com", password="securepassword")
    )
    user = repo.get_by_id(result.user_id)
    assert user is not None
    assert user.first_name == "anita"
    assert user.last_name == ""
    assert result.full_name == "anita"
