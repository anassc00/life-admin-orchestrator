"""BL1 — Notification API schemas."""

import datetime
from uuid import UUID

from ninja import Schema


class NotificationSchema(Schema):
    id: UUID
    type: str
    title: str
    body: str
    is_read: bool
    created_at: datetime.datetime
    data: dict[str, object] = {}


class NotificationListSchema(Schema):
    notifications: list[NotificationSchema]
    unread_count: int


class RegisterPushTokenRequest(Schema):
    token: str
    platform: str = "unknown"


class PushTokenResponse(Schema):
    token: str
    platform: str
    is_active: bool
