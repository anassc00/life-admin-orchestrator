from http import HTTPStatus
from uuid import UUID

from django.db import transaction
from ninja import Router

from adapters.api.users.schemas import (
    ChangePasswordRequest,
    CreateTokenRequest,
    ErrorResponse,
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordConfirmSchema,
    ResetPasswordRequestResponseSchema,
    ResetPasswordRequestSchema,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
)
from application.dtos.user import (
    AuthenticateUserCommand,
    ChangePasswordCommand,
    GetUserProfileQuery,
    RegisterUserCommand,
    ResetPasswordConfirmCommand,
    ResetPasswordRequestCommand,
    UpdateProfileCommand,
)
from domain.exceptions.user import (
    EmailAlreadyTakenError,
    InvalidCredentialsError,
    InvalidCurrentPasswordError,
    InvalidResetTokenError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from infrastructure.auth_tokens import issue_api_token
from infrastructure.di import (
    get_authenticate_user_use_case,
    get_change_password_use_case,
    get_register_user_use_case,
    get_reset_password_confirm_use_case,
    get_reset_password_request_use_case,
    get_update_profile_use_case,
    get_user_profile_use_case,
)

router = Router(tags=["auth"])


def _require_auth(request) -> tuple[str | None, UUID | None]:
    """Return (error_msg, user_id) — exactly one will be None."""
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return "Inicia sesión para continuar.", None
    try:
        return None, UUID(user_id_str)
    except ValueError:
        return "La sesión no es válida.", None


@router.post(
    "/register",
    response={
        HTTPStatus.CREATED: RegisterResponse,
        HTTPStatus.CONFLICT: ErrorResponse,
    },
    summary="Create an independent user account",
)
def register(request, payload: RegisterRequest):
    """Public sign-up; only the first account receives the bootstrap admin role."""
    from infrastructure.django_app.models.user import UserModel

    user_count = UserModel.objects.count()
    uc = get_register_user_use_case()
    try:
        with transaction.atomic():
            result = uc.execute(
                RegisterUserCommand(
                    alias=payload.alias,
                    email=payload.email,
                    password=payload.password,
                    is_admin=user_count == 0,
                )
            )
            token = issue_api_token(result.user_id) if payload.issue_token else None

        if not payload.issue_token:
            request.session.cycle_key()
            request.session["user_id"] = str(result.user_id)
            request.session["full_name"] = result.full_name
        return HTTPStatus.CREATED, RegisterResponse(
            user_id=result.user_id,
            email=result.email,
            full_name=result.full_name,
            is_admin=result.is_admin,
            token=token,
        )
    except UserAlreadyExistsError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))


@router.post(
    "/login",
    response={HTTPStatus.OK: UserResponse, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Authenticate a user",
)
def login(request, payload: LoginRequest):
    uc = get_authenticate_user_use_case()
    try:
        result = uc.execute(
            AuthenticateUserCommand(
                email=payload.email,
                password=payload.password,
            )
        )
        request.session["user_id"] = str(result.user_id)
        request.session["full_name"] = result.full_name
        return HTTPStatus.OK, UserResponse(
            user_id=result.user_id,
            email=result.email,
            full_name=result.full_name,
            is_admin=result.is_admin,
        )
    except InvalidCredentialsError as exc:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=str(exc))


@router.get(
    "/me",
    response={HTTPStatus.OK: UserResponse, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Get authenticated user profile",
)
def me(request):
    err, user_id = _require_auth(request)
    if err:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=err)

    uc = get_user_profile_use_case()
    try:
        result = uc.execute(GetUserProfileQuery(user_id=user_id))
        return HTTPStatus.OK, UserResponse(
            user_id=result.user_id,
            email=result.email,
            full_name=result.full_name,
            is_admin=result.is_admin,
        )
    except UserNotFoundError:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(
            detail="El usuario de esta sesión ya no existe."
        )


@router.patch(
    "/me",
    response={
        HTTPStatus.OK: UserResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.CONFLICT: ErrorResponse,
    },
    summary="Update profile (first name, last name, email)",
)
def update_profile(request, payload: UpdateProfileRequest):
    """U4 — Update the authenticated user's profile."""
    err, user_id = _require_auth(request)
    if err:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=err)

    uc = get_update_profile_use_case()
    try:
        result = uc.execute(
            UpdateProfileCommand(
                user_id=user_id,
                first_name=payload.first_name,
                last_name=payload.last_name,
                email=payload.email,
            )
        )
        # Refresh session full_name if it changed
        if payload.first_name or payload.last_name:
            request.session["full_name"] = result.full_name
        return HTTPStatus.OK, UserResponse(
            user_id=result.user_id,
            email=result.email,
            full_name=result.full_name,
            is_admin=result.is_admin,
        )
    except UserNotFoundError:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(
            detail="El usuario de esta sesión ya no existe."
        )
    except EmailAlreadyTakenError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))


@router.post(
    "/me/change-password",
    response={
        HTTPStatus.OK: dict,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Change password (requires current password)",
)
def change_password(request, payload: ChangePasswordRequest):
    """U5 — Change password for the authenticated user."""
    err, user_id = _require_auth(request)
    if err:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=err)

    uc = get_change_password_use_case()
    try:
        uc.execute(
            ChangePasswordCommand(
                user_id=user_id,
                current_password=payload.current_password,
                new_password=payload.new_password,
            )
        )
        return HTTPStatus.OK, {"detail": "Contraseña actualizada."}
    except UserNotFoundError:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(
            detail="El usuario de esta sesión ya no existe."
        )
    except InvalidCurrentPasswordError as exc:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=str(exc))


@router.post(
    "/password-reset/request",
    response={HTTPStatus.OK: ResetPasswordRequestResponseSchema},
    summary="Request a password reset token (sent via email in production)",
)
def password_reset_request(request, payload: ResetPasswordRequestSchema):
    """U3 — Initiate password reset. Token is returned in response (dev mode)."""
    uc = get_reset_password_request_use_case()
    result = uc.execute(ResetPasswordRequestCommand(email=payload.email))
    return HTTPStatus.OK, {"detail": result.detail, "reset_token": result.reset_token}


@router.post(
    "/password-reset/confirm",
    response={
        HTTPStatus.OK: dict,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Confirm password reset using the token",
)
def password_reset_confirm(request, payload: ResetPasswordConfirmSchema):
    """U3 — Set a new password using a valid reset token."""
    uc = get_reset_password_confirm_use_case()
    try:
        uc.execute(
            ResetPasswordConfirmCommand(
                token=payload.token,
                new_password=payload.new_password,
            )
        )
        return HTTPStatus.OK, {"detail": "Contraseña restablecida."}
    except InvalidResetTokenError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except UserNotFoundError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.post(
    "/logout",
    response={HTTPStatus.OK: dict},
    summary="End the current session",
)
def logout(request):
    request.session.flush()
    return HTTPStatus.OK, {"detail": "Sesión cerrada."}


@router.post(
    "/token",
    response={
        HTTPStatus.CREATED: TokenResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Issue a bearer token for mobile / API clients (CP1)",
)
def create_token(request, payload: CreateTokenRequest):
    """Authenticate with email+password and receive a long-lived bearer token.

    Include the token in subsequent requests as: Authorization: Bearer <token>
    """
    uc = get_authenticate_user_use_case()
    try:
        result = uc.execute(AuthenticateUserCommand(email=payload.email, password=payload.password))
    except InvalidCredentialsError as exc:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=str(exc))

    raw_token = issue_api_token(result.user_id, payload.name)
    return HTTPStatus.CREATED, TokenResponse(
        token=raw_token,
        user_id=result.user_id,
        email=result.email,
        full_name=result.full_name,
    )


@router.delete(
    "/token",
    response={HTTPStatus.OK: dict, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Revoke the current bearer token",
)
def revoke_token(request):
    """Deactivate the bearer token used in this request."""
    import hashlib

    from infrastructure.django_app.models.api_token import APITokenModel

    auth_header = request.META.get("HTTP_AUTHORIZATION", "")
    if not auth_header.startswith("Bearer "):
        err, _ = _require_auth(request)
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(
            detail=err or "No se recibió la credencial de sesión."
        )

    raw_token = auth_header[7:].strip()
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    updated = APITokenModel.objects.filter(token_hash=token_hash).update(is_active=False)
    if not updated:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="La sesión no existe.")
    return HTTPStatus.OK, {"detail": "Sesión revocada."}
