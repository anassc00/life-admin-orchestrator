"""Bearer token middleware for mobile API clients.

Validates the Authorization: Bearer <token> header and injects user_id
into the session dict (without persisting it) so existing endpoints work
unchanged — they all read from request.session.get("user_id").
"""

import hashlib
import logging
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

logger = logging.getLogger(__name__)


class BearerTokenMiddleware:
    """Validate bearer tokens and inject user_id into request.session."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if auth_header.startswith("Bearer "):
            token_value = auth_header[7:].strip()
            if token_value:
                user_id = self._validate(token_value)
                if user_id:
                    # Inject into session without persisting (modified stays False)
                    request.session["user_id"] = str(user_id)
                    request.session.modified = False
        return self.get_response(request)

    @staticmethod
    def _validate(token_value: str) -> str | None:
        from infrastructure.django_app.models.api_token import APITokenModel

        token_hash = hashlib.sha256(token_value.encode()).hexdigest()
        from django.utils import timezone

        try:
            obj = APITokenModel.objects.get(token_hash=token_hash, is_active=True)
            # Non-critical: update last_used_at without raising on failure
            APITokenModel.objects.filter(pk=obj.pk).update(last_used_at=timezone.now())
            return str(obj.user_id)
        except APITokenModel.DoesNotExist:
            return None
