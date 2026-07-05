"""BL1 — Typed domain exceptions for notifications."""


class NotificationNotFoundError(Exception):
    pass


class NotificationAccessForbiddenError(Exception):
    pass
