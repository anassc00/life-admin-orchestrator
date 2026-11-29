"""Issue bearer credentials while persisting only their hash."""

import hashlib
import secrets
from uuid import UUID

from infrastructure.django_app.models.api_token import APITokenModel


def issue_api_token(user_id: UUID, name: str = "mobile") -> str:
    raw_token = secrets.token_hex(32)
    APITokenModel.objects.create(
        user_id=user_id,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        name=name,
    )
    return raw_token
