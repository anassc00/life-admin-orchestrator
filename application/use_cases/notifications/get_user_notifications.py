"""BL1 — List all notifications for a user, newest first."""

from uuid import UUID

from domain.entities.notifications import Notification
from domain.repositories.notifications import NotificationRepository


class GetUserNotificationsUseCase:
    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def execute(self, user_id: UUID) -> list[Notification]:
        notifications = self._repo.list_by_user(user_id)
        return sorted(notifications, key=lambda n: n.created_at, reverse=True)
