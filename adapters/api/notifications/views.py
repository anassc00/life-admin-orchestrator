"""BL1 — Notifications API endpoints."""

from http import HTTPStatus
from uuid import UUID

from ninja import Router

from adapters.api.notifications.schemas import (
    NotificationListSchema,
    NotificationSchema,
    PushTokenResponse,
    RegisterPushTokenRequest,
)
from adapters.api.users.schemas import ErrorResponse
from domain.exceptions.notifications import NotificationNotFoundError
from infrastructure.di import (
    get_mark_all_notifications_read_use_case,
    get_mark_notification_read_use_case,
    get_user_notifications_use_case,
)

router = Router(tags=["Notifications"])


@router.post(
    "/push-tokens",
    response={
        HTTPStatus.OK: PushTokenResponse,
        HTTPStatus.BAD_REQUEST: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Register or reactivate a native push token",
)
def register_push_token(request, payload: RegisterPushTokenRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from infrastructure.django_app.models.push import PushTokenModel

    token = payload.token.strip()
    if not token:
        return HTTPStatus.BAD_REQUEST, ErrorResponse(
            detail="Se requiere el identificador del dispositivo para recibir notificaciones."
        )
    record, _ = PushTokenModel.objects.update_or_create(
        token=token,
        defaults={"user_id": UUID(user_id_str), "platform": payload.platform, "is_active": True},
    )
    return HTTPStatus.OK, PushTokenResponse(
        token=record.token, platform=record.platform, is_active=record.is_active
    )


@router.delete(
    "/push-tokens",
    response={HTTPStatus.OK: dict, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Deactivate a native push token",
)
def unregister_push_token(request, payload: RegisterPushTokenRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from infrastructure.django_app.models.push import PushTokenModel

    updated = PushTokenModel.objects.filter(user_id=UUID(user_id_str), token=payload.token).update(
        is_active=False
    )
    return HTTPStatus.OK, {"deactivated": bool(updated)}


@router.get(
    "",
    response={HTTPStatus.OK: NotificationListSchema, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="List notifications for the authenticated user",
)
def list_notifications(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    user_id = UUID(user_id_str)
    uc = get_user_notifications_use_case()
    notifications = uc.execute(user_id)

    from infrastructure.repositories.notifications import DjangoNotificationRepository

    unread_count = DjangoNotificationRepository().get_unread_count(user_id)

    return HTTPStatus.OK, NotificationListSchema(
        notifications=[
            NotificationSchema(
                id=n.id,
                type=n.type.value,
                title=n.title,
                body=n.body,
                is_read=n.is_read,
                created_at=n.created_at,
                data=n.data,
            )
            for n in notifications
        ],
        unread_count=unread_count,
    )


@router.post(
    "/{notification_id}/read",
    response={
        HTTPStatus.OK: NotificationSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.NOT_FOUND: ErrorResponse,
    },
    summary="Mark a notification as read",
)
def mark_notification_read(request, notification_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    try:
        get_mark_notification_read_use_case().execute(notification_id, UUID(user_id_str))
    except NotificationNotFoundError:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail="No se encontró la notificación.")

    from infrastructure.repositories.notifications import DjangoNotificationRepository

    updated = DjangoNotificationRepository().get_by_id(notification_id)
    return HTTPStatus.OK, NotificationSchema(
        id=updated.id,
        type=updated.type.value,
        title=updated.title,
        body=updated.body,
        is_read=updated.is_read,
        created_at=updated.created_at,
        data=updated.data,
    )


@router.post(
    "/read-all",
    response={HTTPStatus.OK: dict, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Mark all notifications as read",
)
def mark_all_notifications_read(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    get_mark_all_notifications_read_use_case().execute(UUID(user_id_str))
    return HTTPStatus.OK, {"ok": True}
