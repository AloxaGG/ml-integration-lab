"""Health и readiness сервиса предсказаний, диагностика отказа уведомлений."""

import json
import logging

import httpx
import pytest

from app.notification_client import NotificationClient, NotificationServiceError
from app.observability import LOGGER_NAME, JsonLinesFormatter
from src.config import SERVICE_NAME

VALID_PAYLOAD = {
    "sepal_length": 5.1,
    "sepal_width": 3.5,
    "petal_length": 1.4,
    "petal_width": 0.2,
}


def json_logs(caplog):
    formatter = JsonLinesFormatter(SERVICE_NAME)
    return [
        json.loads(formatter.format(record))
        for record in caplog.records
        if record.name == LOGGER_NAME
    ]


def metric_value(client, line_prefix):
    for line in client.get("/metrics").text.splitlines():
        if line.startswith(line_prefix):
            return float(line.rsplit(" ", 1)[1])
    return 0.0


# --- health ------------------------------------------------------------------


@pytest.mark.parametrize("mode", ["ok", "not_ready", "down"])
def test_health_is_200_regardless_of_notification_service(client, notification_service, mode):
    notification_service.mode = mode

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert notification_service.ready_calls == []  # health не ходит к соседу
    assert notification_service.requests == []


# --- readiness ---------------------------------------------------------------


def test_ready_when_model_and_notifier_are_ready(client, notification_service):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "reason": None,
        "checks": {"model": "ok", "notification_service": "ok"},
    }
    assert len(notification_service.ready_calls) == 1


@pytest.mark.parametrize(
    ("mode", "reason"),
    [
        ("not_ready", "notification_service_not_ready"),
        ("down", "notification_service_unavailable"),
        ("timeout", "notification_timeout"),
    ],
)
def test_not_ready_when_notifier_fails(client, notification_service, mode, reason):
    notification_service.mode = mode

    response = client.get("/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["reason"] == reason
    assert body["checks"] == {"model": "ok", "notification_service": reason}


def test_not_ready_without_model(client_without_model):
    response = client_without_model.get("/ready")

    assert response.status_code == 503
    assert response.json()["reason"] == "model_not_ready"


def test_readiness_sends_no_messages(client, notification_service):
    for _ in range(3):
        client.get("/ready")

    assert notification_service.requests == []
    assert notification_service.messages == {}


def test_ready_body_has_no_internal_details(client, notification_service):
    notification_service.mode = "not_ready"

    text = client.get("/ready").text

    for secret in ("http://", "notify.test", "Traceback", "\\", "/app/"):
        assert secret not in text


def test_ready_check_uses_explicit_short_timeout():
    seen = {}

    def handler(request):
        seen["timeout"] = request.extensions["timeout"]
        return httpx.Response(200, json={"status": "ready"})

    client = NotificationClient(
        "http://notify.test", timeout=2.0, ready_timeout=0.5,
        transport=httpx.MockTransport(handler),
    )
    client.check_ready()

    assert seen["timeout"]["read"] == 0.5
    assert seen["timeout"]["connect"] == 0.5


def test_ready_check_reports_upstream_reason():
    def handler(request):
        return httpx.Response(503, json={"status": "not_ready", "reason": "storage_unavailable"})

    client = NotificationClient("http://notify.test", 1.0, transport=httpx.MockTransport(handler))

    with pytest.raises(NotificationServiceError) as error:
        client.check_ready()

    assert error.value.reason == "notification_service_not_ready"
    assert error.value.upstream_reason == "storage_unavailable"


# --- отказ при POST /predict ------------------------------------------------------


def test_predict_fails_with_integration_error_when_storage_unavailable(
    client, notification_service, caplog
):
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)
    notification_service.mode = "not_ready"

    response = client.post(
        "/predict", json=VALID_PAYLOAD, headers={"X-Request-ID": "lab13-fail-1"}
    )

    assert response.status_code == 502
    assert response.json()["reason"] == "notification_service_not_ready"
    assert notification_service.messages == {}
    # тот же request_id ушёл соседу — по нему ищется запись в его журнале
    assert notification_service.requests[0]["headers"]["x-request-id"] == "lab13-fail-1"
    errors = [e for e in json_logs(caplog) if e["level"] == "ERROR"]
    assert {e["event"] for e in errors} == {"notification_failed", "http_request"}
    failed = [e for e in errors if e["event"] == "notification_failed"][0]
    assert failed["request_id"] == "lab13-fail-1"
    assert failed["error_type"] == "integration"
    assert failed["upstream_status"] == 503
    assert failed["upstream_reason"] == "storage_unavailable"


def test_failure_is_visible_in_5xx_metric(client, notification_service):
    prefix = (
        'api_http_requests_total{method="POST",route="/predict",'
        'service="prediction-service",status_class="5xx"}'
    )
    before = metric_value(client, prefix)
    notification_service.mode = "not_ready"

    client.post("/predict", json=VALID_PAYLOAD)
    client.post("/predict", json=VALID_PAYLOAD)

    assert metric_value(client, prefix) == before + 2


def test_retry_does_not_fix_storage_failure(client, notification_service):
    """Повтор того же запроса упирается в ту же причину: нужен ремонт хранилища."""
    notification_service.mode = "not_ready"
    headers = {"X-Request-ID": "lab13-retry"}

    first = client.post("/predict", json=VALID_PAYLOAD, headers=headers)
    second = client.post("/predict", json=VALID_PAYLOAD, headers=headers)

    assert first.status_code == second.status_code == 502
    assert first.json()["reason"] == second.json()["reason"]

    notification_service.mode = "ok"
    recovered = client.post("/predict", json=VALID_PAYLOAD, headers=headers)
    assert recovered.status_code == 200
    assert recovered.json()["notification_status"] == "created"
