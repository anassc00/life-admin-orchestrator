"""BL1 — Unit tests for notification use cases."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from application.use_cases.notifications.create_notification import CreateNotificationUseCase
from application.use_cases.notifications.get_user_notifications import GetUserNotificationsUseCase
from application.use_cases.notifications.mark_all_notifications_read import (
    MarkAllNotificationsReadUseCase,
)
from application.use_cases.notifications.mark_notification_read import MarkNotificationReadUseCase
from domain.entities.notifications import Notification, NotificationType
from domain.exceptions.notifications import NotificationNotFoundError
from domain.repositories.notifications import NotificationRepository


class FakeNotificationRepository(NotificationRepository):
    def __init__(self) -> None:
        self._store: dict = {}

    def save(self, notification: Notification) -> None:
        self._store[notification.id] = notification

    def get_by_id(self, notification_id) -> Notification | None:
        return self._store.get(notification_id)

    def list_by_user(self, user_id) -> list[Notification]:
        return [n for n in self._store.values() if n.user_id == user_id]

    def mark_as_read(self, notification_id) -> None:
        n = self._store.get(notification_id)
        if n:
            self._store[notification_id] = n.model_copy(update={"is_read": True})

    def mark_all_as_read(self, user_id) -> None:
        for nid, n in self._store.items():
            if n.user_id == user_id:
                self._store[nid] = n.model_copy(update={"is_read": True})

    def delete_older_than(self, cutoff: datetime) -> int:
        before = len(self._store)
        self._store = {k: v for k, v in self._store.items() if v.created_at >= cutoff}
        return before - len(self._store)

    def get_unread_count(self, user_id) -> int:
        return sum(1 for n in self._store.values() if n.user_id == user_id and not n.is_read)


_USER = uuid4()
_NOW = datetime(2026, 7, 4, 12, 0, tzinfo=UTC)


class TestCreateNotificationUseCase:
    def test_creates_and_persists(self) -> None:
        repo = FakeNotificationRepository()
        uc = CreateNotificationUseCase(repo)
        notification = uc.execute(
            user_id=_USER,
            type=NotificationType.INVOICE_DUE,
            title="Invoice due soon",
            body="Your invoice expires in 3 days.",
        )
        assert notification.user_id == _USER
        assert notification.type == NotificationType.INVOICE_DUE
        assert not notification.is_read
        assert len(repo.list_by_user(_USER)) == 1


class TestGetUserNotificationsUseCase:
    def test_returns_empty_for_new_user(self) -> None:
        repo = FakeNotificationRepository()
        uc = GetUserNotificationsUseCase(repo)
        assert uc.execute(_USER) == []

    def test_returns_only_user_notifications(self) -> None:
        repo = FakeNotificationRepository()
        other_user = uuid4()
        CreateNotificationUseCase(repo).execute(_USER, NotificationType.BUDGET_EXCEEDED, "t", "b")
        CreateNotificationUseCase(repo).execute(other_user, NotificationType.INVOICE_DUE, "t", "b")
        result = GetUserNotificationsUseCase(repo).execute(_USER)
        assert len(result) == 1
        assert result[0].user_id == _USER

    def test_unread_count(self) -> None:
        repo = FakeNotificationRepository()
        CreateNotificationUseCase(repo).execute(_USER, NotificationType.SAVINGS_MILESTONE, "t", "b")
        CreateNotificationUseCase(repo).execute(_USER, NotificationType.INVOICE_DUE, "t", "b")
        assert repo.get_unread_count(_USER) == 2


class TestMarkNotificationReadUseCase:
    def test_marks_single_notification_as_read(self) -> None:
        repo = FakeNotificationRepository()
        n = CreateNotificationUseCase(repo).execute(_USER, NotificationType.INVOICE_DUE, "t", "b")
        MarkNotificationReadUseCase(repo).execute(n.id, _USER)
        updated = repo.list_by_user(_USER)[0]
        assert updated.is_read

    def test_raises_if_not_found(self) -> None:
        repo = FakeNotificationRepository()
        with pytest.raises(NotificationNotFoundError):
            MarkNotificationReadUseCase(repo).execute(uuid4(), _USER)


class TestMarkAllNotificationsReadUseCase:
    def test_marks_all_as_read(self) -> None:
        repo = FakeNotificationRepository()
        CreateNotificationUseCase(repo).execute(_USER, NotificationType.INVOICE_DUE, "t", "b")
        CreateNotificationUseCase(repo).execute(_USER, NotificationType.BUDGET_EXCEEDED, "t", "b")
        MarkAllNotificationsReadUseCase(repo).execute(_USER)
        assert repo.get_unread_count(_USER) == 0

    def test_does_not_affect_other_users(self) -> None:
        repo = FakeNotificationRepository()
        other = uuid4()
        CreateNotificationUseCase(repo).execute(_USER, NotificationType.INVOICE_DUE, "t", "b")
        CreateNotificationUseCase(repo).execute(other, NotificationType.INVOICE_DUE, "t", "b")
        MarkAllNotificationsReadUseCase(repo).execute(_USER)
        assert repo.get_unread_count(other) == 1
