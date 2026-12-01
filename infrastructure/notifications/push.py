"""Best-effort Expo push delivery; in-app notifications remain the source of truth."""

import json
from urllib.request import Request, urlopen

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


def send_push_notification(user_id, title: str, body: str, data: dict | None = None) -> dict:
    from infrastructure.django_app.models.push import PushTokenModel

    tokens = list(
        PushTokenModel.objects.filter(user_id=user_id, is_active=True).values_list(
            "token", flat=True
        )
    )
    if not tokens:
        return {"sent": 0, "tokens": 0}
    messages = [{"to": token, "title": title, "body": body, "data": data or {}} for token in tokens]
    request = Request(
        EXPO_PUSH_URL,
        data=json.dumps(messages).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:  # noqa: S310 - fixed trusted Expo endpoint
            payload = json.loads(response.read().decode("utf-8"))
    except Exception:
        return {"sent": 0, "tokens": len(tokens), "failed": len(tokens)}

    results = payload.get("data", []) if isinstance(payload, dict) else []
    for token, result in zip(tokens, results):
        if result.get("status") == "error" and result.get("details", {}).get("error") in {
            "DeviceNotRegistered",
            "InvalidCredentials",
        }:
            PushTokenModel.objects.filter(token=token).update(is_active=False)
    return {
        "sent": sum(1 for result in results if result.get("status") == "ok"),
        "tokens": len(tokens),
    }
