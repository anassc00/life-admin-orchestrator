"""BL1 — Create and persist a new in-app notification."""

from datetime import UTC, datetime
from uuid import UUID

from domain.entities.notifications import Notification, NotificationType
from domain.repositories.notifications import NotificationRepository


class CreateNotificationUseCase:
    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def execute(
        self,
        user_id: UUID,
        type: NotificationType,
        title: str,
        body: str,
        data: dict[str, object] | None = None,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            type=type,
            title=title,
            body=body,
            created_at=datetime.now(tz=UTC),
            data=data or {},
        )
        self._repo.save(notification)
        return notification
