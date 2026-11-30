import hashlib
from typing import Any
from unittest.mock import patch

import pytest
from django.test import Client

from infrastructure.django_app.models.api_token import APITokenModel
from infrastructure.django_app.models.user import UserModel

pytestmark = pytest.mark.django_db


def register(client: Client, **overrides: Any) -> Any:
    payload = {"alias": "  anita  ", "email": "ana@example.com", "password": "securepassword"}
    return client.post(
        "/api/v1/auth/register", payload | overrides, content_type="application/json"
    )


def test_registration_starts_web_session_and_accepts_alias(client: Client) -> None:
    response = register(client)
    assert response.status_code == 201
    assert response.json()["full_name"] == "anita"
    assert response.json()["token"] is None
    assert client.get("/api/auth/me").json()["full_name"] == "anita"
    assert client.get("/dashboard/").status_code == 200
    user = UserModel.objects.get()
    assert user.first_name == "anita"
    assert user.last_name == ""


def test_mobile_registration_returns_working_bearer_token_without_login(client: Client) -> None:
    response = register(client, issue_token=True)
    assert response.status_code == 201
    data = response.json()
    token = data["token"]
    assert "user_id" not in client.session
    assert APITokenModel.objects.get().token_hash == hashlib.sha256(token.encode()).hexdigest()
    mobile = Client()  # No registration session cookie, just like a fresh app launch.
    profile = mobile.get("/api/v1/auth/me", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert profile.status_code == 200
    assert profile.json()["user_id"] == data["user_id"]
    assert profile.json()["full_name"] == "anita"


@pytest.mark.parametrize("alias", ["", "   ", "a" * 151])
def test_invalid_alias_does_not_create_user_or_credentials(client: Client, alias: str) -> None:
    assert register(client, alias=alias, issue_token=True).status_code == 422
    assert not UserModel.objects.exists()
    assert not APITokenModel.objects.exists()


def test_each_user_can_register_an_independent_account(client: Client) -> None:
    admin = register(client).json()
    another_client = Client()
    created = register(another_client, email="other@example.com", alias="other", issue_token=True)
    assert created.status_code == 201
    assert created.json()["token"]
    assert created.json()["is_admin"] is False
    profile = another_client.get(
        "/api/v1/auth/me", HTTP_AUTHORIZATION=f"Bearer {created.json()['token']}"
    )
    assert profile.json()["user_id"] == created.json()["user_id"]
    assert client.get("/api/auth/me").json()["user_id"] == admin["user_id"]
    assert register(client).status_code == 409
    assert UserModel.objects.count() == 2


def test_token_failure_rolls_back_registration(client: Client) -> None:
    with patch("adapters.api.users.views.issue_api_token", side_effect=RuntimeError("unavailable")):
        with pytest.raises(RuntimeError, match="unavailable"):
            register(client, issue_token=True)
    assert not UserModel.objects.exists()
    assert not APITokenModel.objects.exists()
    assert "user_id" not in client.session


def test_web_registration_rotates_anonymous_session(client: Client) -> None:
    session = client.session
    session["visited"] = True
    session.save()
    old_key = session.session_key
    assert register(client).status_code == 201
    assert client.session.session_key != old_key
    assert client.session["user_id"] == str(UserModel.objects.get().id)


def test_registration_does_not_seed_financial_data(client: Client) -> None:
    from django.apps import apps

    response = register(client, issue_token=True)
    assert response.status_code == 201
    user_id = response.json()["user_id"]
    for model in apps.get_app_config("life_admin").get_models():
        if model in (APITokenModel,):
            continue
        if any(field.attname == "user_id" for field in model._meta.fields):
            assert not model._default_manager.filter(user_id=user_id).exists(), model.__name__


@pytest.mark.parametrize(
    "supported,defaults", [(["USD", "VES"], ["USD"]), (["USD"], ["VES"]), ([], [])]
)
def test_account_creation_rejects_ambiguous_currency(
    client: Client, supported: list[str], defaults: list[str]
) -> None:
    register(client)
    response = client.post(
        "/api/v1/finance/accounts",
        {
            "name": "Mi cuenta",
            "type": "cash",
            "supported_currencies": supported,
            "default_currencies": defaults,
        },
        content_type="application/json",
    )
    assert response.status_code == 422


def test_new_account_uses_one_currency(client: Client) -> None:
    register(client)
    response = client.post(
        "/api/v1/finance/accounts",
        {
            "name": "Mi cuenta",
            "type": "bank",
            "supported_currencies": ["VES"],
            "default_currencies": ["VES"],
        },
        content_type="application/json",
    )
    assert response.status_code == 201
    accounts = client.get("/api/v1/finance/accounts").json()
    assert len(accounts) == 1
    assert accounts[0]["supported_currencies"] == accounts[0]["default_currencies"] == ["VES"]


def test_notification_inbox_and_read_actions_are_user_scoped(client: Client) -> None:
    from uuid import uuid4

    from django.utils import timezone

    from infrastructure.django_app.models.notifications import NotificationModel

    user = register(client).json()
    own = NotificationModel.objects.create(
        user_id=user["user_id"],
        type="bank_fee_review",
        title="Revisa las comisiones",
        body="Revisa tus cuentas en VES.",
        created_at=timezone.now(),
    )
    other = NotificationModel.objects.create(
        user_id=uuid4(),
        type="bank_fee_review",
        title="Privada",
        body="Otra cuenta",
        created_at=timezone.now(),
    )
    response = client.get("/api/v1/notifications").json()
    assert response["unread_count"] == 1
    assert [item["id"] for item in response["notifications"]] == [str(own.id)]
    assert client.post(f"/api/v1/notifications/{other.id}/read").status_code == 404
    other.refresh_from_db()
    assert not other.is_read
    assert client.post(f"/api/v1/notifications/{own.id}/read").status_code == 200
    assert client.get("/api/v1/notifications").json()["unread_count"] == 0
