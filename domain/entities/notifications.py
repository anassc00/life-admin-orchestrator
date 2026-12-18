"""BL1 — In-app notification entity."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class NotificationType(StrEnum):
    BUDGET_EXCEEDED = "budget_exceeded"
    INVOICE_DUE = "invoice_due"
    SAVINGS_MILESTONE = "savings_milestone"
    RECURRING_FAILED = "recurring_failed"
    BANK_FEE_REVIEW = "bank_fee_review"
    RATES_UPDATED = "rates_updated"
    EXPENSE_UNBUDGETED = "expense_unbudgeted"
    ACCOUNT_NEGATIVE = "account_negative"


class Notification(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    type: NotificationType
    title: str
    body: str
    is_read: bool = False
    created_at: datetime
    data: dict[str, object] = {}
