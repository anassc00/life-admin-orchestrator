"""BL1 — Mark a single notification as read."""

from uuid import UUID

from domain.exceptions.notifications import NotificationNotFoundError
from domain.repositories.notifications import NotificationRepository


class MarkNotificationReadUseCase:
    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def execute(self, notification_id: UUID, user_id: UUID) -> None:
        notification = self._repo.get_by_id(notification_id)
        if notification is None or notification.user_id != user_id:
            raise NotificationNotFoundError(notification_id)
        self._repo.mark_as_read(notification_id)
