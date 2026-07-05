"""BL1 — Mark all notifications for a user as read."""

from uuid import UUID

from domain.repositories.notifications import NotificationRepository


class MarkAllNotificationsReadUseCase:
    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def execute(self, user_id: UUID) -> None:
        self._repo.mark_all_as_read(user_id)
