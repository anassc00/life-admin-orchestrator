from uuid import UUID


class UserAlreadyExistsError(Exception):
    def __init__(self, email: str) -> None:
        super().__init__(f"Ya existe un usuario con el correo '{email}'.")
        self.email = email


class InvalidCredentialsError(Exception):
    def __init__(self) -> None:
        super().__init__("Correo o contraseña incorrectos.")


class UserNotFoundError(Exception):
    def __init__(self, user_id: UUID) -> None:
        super().__init__(f"No se encontró el usuario '{user_id}'.")
        self.user_id = user_id


class EmailAlreadyTakenError(Exception):
    def __init__(self, email: str) -> None:
        super().__init__(f"El correo '{email}' ya está registrado en otra cuenta.")
        self.email = email


class InvalidCurrentPasswordError(Exception):
    def __init__(self) -> None:
        super().__init__("La contraseña actual es incorrecta.")


class InvalidResetTokenError(Exception):
    def __init__(self) -> None:
        super().__init__("El enlace de recuperación no es válido, venció o ya se utilizó.")


class AdminRequiredError(Exception):
    def __init__(self) -> None:
        super().__init__("Esta acción requiere permisos de administrador.")
