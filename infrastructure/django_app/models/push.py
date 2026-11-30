"""Device push-token registrations used by native notification delivery."""

import uuid

from django.db import models


class PushTokenModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    token = models.CharField(max_length=512, unique=True)
    platform = models.CharField(max_length=20, default="unknown")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "push_tokens"
        indexes = [
            models.Index(
                fields=["user_id", "is_active"],
                name="push_tokens_user_active_idx",
            )
        ]
