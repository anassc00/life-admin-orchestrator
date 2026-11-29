from application.dtos.user import RegisterUserCommand, UserRegisteredResponse
from domain.entities.user import User
from domain.exceptions.user import UserAlreadyExistsError
from domain.repositories.user import PasswordHasher, UserRepository


class RegisterUserUseCase:
    def __init__(self, user_repo: UserRepository, password_hasher: PasswordHasher) -> None:
        self._repo = user_repo
        self._hasher = password_hasher

    def execute(self, command: RegisterUserCommand) -> UserRegisteredResponse:
        existing = self._repo.get_by_email(command.email)
        if existing is not None:
            raise UserAlreadyExistsError(command.email)

        hashed = self._hasher.hash(command.password)
        user = User(
            first_name=command.alias,
            last_name="",
            email=command.email,
            hashed_password=hashed,
            is_admin=command.is_admin,
        )
        self._repo.save(user)

        return UserRegisteredResponse(
            user_id=user.id,
            email=user.email,
            full_name=user.display_name,
            is_admin=user.is_admin,
        )
