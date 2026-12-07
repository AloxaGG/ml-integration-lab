"""HTTP-интеграция с сервисом уведомлений.

Фейковый сервис уведомлений (``tests/conftest.py``) повторяет контракт
настоящего: 201 created, 200 duplicate, 409 conflict. Отказы моделируются
режимами фейка и реальным подключением к закрытому порту.
"""

import socket
import uuid

import httpx
import pytest

from app.notification_client import NotificationClient, NotificationServiceError

VALID_PAYLOAD = {
    "sepal_length": 5.1,
    "sepal_width": 3.5,
    "petal_length": 1.4,
    "petal_width": 0.2,
}


def make_client(handler, timeout=1.0):
    return NotificationClient(
        "http://notify.test", timeout=timeout, transport=httpx.MockTransport(handler)
    )


def free_port() -> int:
    """Порт, на котором заведомо никто не слушает."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


# --- клиент ------------------------------------------------------------------


def test_send_posts_contract_and_returns_response(notification_service):
    client = make_client(notification_service.handler)
    message_id = str(uuid.uuid4())

    result = client.send(message_id, "Предсказание готово")

    assert result["status"] == "created"
    request = notification_service.requests[0]
    assert request["method"] == "POST"
    assert request["path"] == "/notifications"
    assert request["json"] == {"message_id": message_id, "text": "Предсказание готово"}


def test_repeated_send_returns_duplicate(notification_service):
    client = make_client(notification_service.handler)
    message_id = str(uuid.uuid4())

    client.send(message_id, "текст")

    assert client.send(message_id, "текст")["status"] == "duplicate"


@pytest.mark.parametrize(
    ("mode", "reason"),
    [
        ("down", "notification_service_unavailable"),
        ("timeout", "notification_timeout"),
        ("error", "notification_service_error"),
    ],
)
def test_failures_are_reported_as_integration_errors(notification_service, mode, reason):
    notification_service.mode = mode
    client = make_client(notification_service.handler)

    with pytest.raises(NotificationServiceError) as error:
        client.send(str(uuid.uuid4()), "текст")

    assert error.value.reason == reason


def test_conflict_is_reported(notification_service):
    client = make_client(notification_service.handler)
    message_id = str(uuid.uuid4())
    client.send(message_id, "первый текст")

    with pytest.raises(NotificationServiceError) as error:
        client.send(message_id, "другой текст")

    assert error.value.reason == "notification_conflict"
    assert error.value.status_code == 409


def test_real_connection_refused_is_unavailable():
    """Без моков: настоящий TCP-запрос на закрытый порт."""
    client = NotificationClient(f"http://127.0.0.1:{free_port()}", timeout=1.0)

    with pytest.raises(NotificationServiceError) as error:
        client.send(str(uuid.uuid4()), "текст")

    assert error.value.reason == "notification_service_unavailable"


def test_timeout_is_passed_to_http_client(monkeypatch):
    seen = {}

    def handler(request):
        seen["timeout"] = request.extensions["timeout"]
        return httpx.Response(201, json={"status": "created", "message_id": "x", "filename": "x.txt"})

    make_client(handler, timeout=0.75).send(str(uuid.uuid4()), "текст")

    assert seen["timeout"] == {"connect": 0.75, "read": 0.75, "write": 0.75, "pool": 0.75}


# --- POST /predict -----------------------------------------------------------


def test_predict_sends_notification_over_http(client, notification_service):
    response = client.post("/predict", json=VALID_PAYLOAD)

    assert response.status_code == 200
    body = response.json()
    assert body["notification_status"] == "created"
    assert len(notification_service.requests) == 1
    sent = notification_service.requests[0]["json"]
    assert sent["message_id"] == body["notification_id"]
    assert uuid.UUID(sent["message_id"]).version == 5  # uuid5 от X-Request-ID (практика 12)
    assert "класс 0 (setosa)" in sent["text"]


@pytest.mark.parametrize("mode", ["down", "timeout", "error"])
def test_predict_returns_integration_error_when_notifier_fails(
    client, notification_service, mode
):
    notification_service.mode = mode

    response = client.post("/predict", json=VALID_PAYLOAD)

    assert response.status_code == 502
    body = response.json()
    assert body["error_type"] == "integration"
    assert body["reason"].startswith("notification_")
    assert "errors" not in body  # это не ошибка входных данных (422)


def test_rejected_input_does_not_call_notifier(client, notification_service):
    response = client.post("/predict", json={**VALID_PAYLOAD, "petal_width": 99})

    assert response.status_code == 422
    assert notification_service.requests == []


def test_missing_model_does_not_call_notifier(client_without_model, notification_service):
    response = client_without_model.post("/predict", json=VALID_PAYLOAD)

    assert response.status_code == 503
    assert notification_service.requests == []
