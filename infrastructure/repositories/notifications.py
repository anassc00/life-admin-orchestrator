"""BL1 — Django ORM implementation of NotificationRepository."""

from datetime import datetime
from uuid import UUID

from domain.entities.notifications import Notification, NotificationType
from domain.repositories.notifications import NotificationRepository
from infrastructure.django_app.models.notifications import NotificationModel


class DjangoNotificationRepository(NotificationRepository):
    def save(self, notification: Notification) -> None:
        NotificationModel.objects.update_or_create(
            pk=notification.id,
            defaults={
                "user_id": notification.user_id,
                "type": notification.type.value,
                "title": notification.title,
                "body": notification.body,
                "is_read": notification.is_read,
                "created_at": notification.created_at,
                "data": notification.data,
            },
        )

    def get_by_id(self, notification_id: UUID) -> Notification | None:
        try:
            return self._to_entity(NotificationModel.objects.get(pk=notification_id))
        except NotificationModel.DoesNotExist:
            return None

    def list_by_user(self, user_id: UUID) -> list[Notification]:
        return [
            self._to_entity(r)
            for r in NotificationModel.objects.filter(user_id=user_id).order_by("-created_at")
        ]

    def mark_as_read(self, notification_id: UUID) -> None:
        NotificationModel.objects.filter(pk=notification_id).update(is_read=True)

    def mark_all_as_read(self, user_id: UUID) -> None:
        NotificationModel.objects.filter(user_id=user_id, is_read=False).update(is_read=True)

    def delete_older_than(self, cutoff: datetime) -> int:
        deleted, _ = NotificationModel.objects.filter(created_at__lt=cutoff).delete()
        return deleted

    def get_unread_count(self, user_id: UUID) -> int:
        return NotificationModel.objects.filter(user_id=user_id, is_read=False).count()

    @staticmethod
    def _to_entity(record: NotificationModel) -> Notification:
        return Notification(
            id=record.id,
            user_id=record.user_id,
            type=NotificationType(record.type),
            title=record.title,
            body=record.body,
            is_read=record.is_read,
            created_at=record.created_at,
            data=record.data or {},
        )
