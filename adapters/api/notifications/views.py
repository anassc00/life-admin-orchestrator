"""BL1 — Notifications API endpoints."""

from http import HTTPStatus
from uuid import UUID

from ninja import Router

from adapters.api.notifications.schemas import NotificationListSchema, NotificationSchema
from adapters.api.users.schemas import ErrorResponse
from domain.exceptions.notifications import NotificationNotFoundError
from infrastructure.di import (
    get_mark_all_notifications_read_use_case,
    get_mark_notification_read_use_case,
    get_user_notifications_use_case,
)

router = Router(tags=["Notifications"])


@router.get(
    "",
    response={HTTPStatus.OK: NotificationListSchema, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="List notifications for the authenticated user",
)
def list_notifications(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Not authenticated.")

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
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Not authenticated.")

    try:
        get_mark_notification_read_use_case().execute(notification_id, UUID(user_id_str))
    except NotificationNotFoundError:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail="Notification not found.")

    from infrastructure.repositories.notifications import DjangoNotificationRepository

    updated = DjangoNotificationRepository().get_by_id(notification_id)
    return HTTPStatus.OK, NotificationSchema(
        id=updated.id,
        type=updated.type.value,
        title=updated.title,
        body=updated.body,
        is_read=updated.is_read,
        created_at=updated.created_at,
    )


@router.post(
    "/read-all",
    response={HTTPStatus.OK: dict, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Mark all notifications as read",
)
def mark_all_notifications_read(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Not authenticated.")

    get_mark_all_notifications_read_use_case().execute(UUID(user_id_str))
    return HTTPStatus.OK, {"ok": True}
