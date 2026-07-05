"""BL1 — Notification repository interface."""

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities.notifications import Notification


class NotificationRepository(ABC):
    @abstractmethod
    def save(self, notification: Notification) -> None: ...

    @abstractmethod
    def get_by_id(self, notification_id: UUID) -> Notification | None: ...

    @abstractmethod
    def list_by_user(self, user_id: UUID) -> list[Notification]: ...

    @abstractmethod
    def mark_as_read(self, notification_id: UUID) -> None: ...

    @abstractmethod
    def mark_all_as_read(self, user_id: UUID) -> None: ...

    @abstractmethod
    def delete_older_than(self, cutoff: datetime) -> int:
        """Delete notifications older than cutoff. Returns count deleted."""
        ...

    @abstractmethod
    def get_unread_count(self, user_id: UUID) -> int: ...
