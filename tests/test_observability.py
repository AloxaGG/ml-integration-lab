"""Контекст запроса, JSON-журнал и метрики сервиса предсказаний."""

import json
import logging
import uuid

import pytest
from prometheus_client.parser import text_string_to_metric_families

from app.observability import LOGGER_NAME, JsonLinesFormatter
from app.prediction.service import message_id_for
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


def metric(client, name, **labels):
    text = client.get("/metrics").text
    for family in text_string_to_metric_families(text):
        for sample in family.samples:
            if sample.name == name and all(sample.labels.get(k) == v for k, v in labels.items()):
                return sample.value
    return 0.0


# --- X-Request-ID ------------------------------------------------------------


def test_request_id_is_forwarded_to_notification_service(client, notification_service):
    response = client.post("/predict", json=VALID_PAYLOAD, headers={"X-Request-ID": "req-p12-1"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "req-p12-1"
    sent = notification_service.requests[0]
    assert sent["headers"]["x-request-id"] == "req-p12-1"


def test_generated_request_id_is_returned_and_forwarded(client, notification_service):
    response = client.post("/predict", json=VALID_PAYLOAD)

    request_id = response.headers["X-Request-ID"]
    assert uuid.UUID(request_id).version == 4
    assert notification_service.requests[0]["headers"]["x-request-id"] == request_id


def test_message_id_is_derived_from_request_id(client, notification_service):
    body = client.post(
        "/predict", json=VALID_PAYLOAD, headers={"X-Request-ID": "req-p12-2"}
    ).json()

    assert body["notification_id"] == message_id_for("req-p12-2")
    assert notification_service.requests[0]["json"]["message_id"] == body["notification_id"]


def test_retry_with_same_request_id_is_duplicate(client, notification_service, caplog):
    headers = {"X-Request-ID": "req-p12-retry"}
    first = client.post("/predict", json=VALID_PAYLOAD, headers=headers).json()
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    second = client.post("/predict", json=VALID_PAYLOAD, headers=headers).json()

    assert first["notification_status"] == "created"
    assert second["notification_status"] == "duplicate"
    assert len(notification_service.messages) == 1
    warning = [e for e in json_logs(caplog) if e["event"] == "notification_duplicate"][0]
    assert warning["level"] == "WARNING"
    assert warning["request_id"] == "req-p12-retry"


# --- журнал ------------------------------------------------------------------


def test_successful_request_is_logged_as_json(client, caplog):
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    client.post("/predict", json=VALID_PAYLOAD, headers={"X-Request-ID": "req-p12-log"})

    logs = json_logs(caplog)
    access = [e for e in logs if e["event"] == "http_request"][0]
    assert access["level"] == "INFO"
    assert access["service"] == "prediction-service"
    assert access["request_id"] == "req-p12-log"
    assert (access["method"], access["path"], access["status"]) == ("POST", "/predict", 200)
    assert access["duration_ms"] >= 0
    assert {e["event"] for e in logs} >= {"http_request", "notification_sent", "prediction_completed"}


def test_integration_failure_is_logged_as_error(client, notification_service, caplog):
    notification_service.mode = "down"
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    client.post("/predict", json=VALID_PAYLOAD, headers={"X-Request-ID": "req-p12-down"})

    errors = [e for e in json_logs(caplog) if e["level"] == "ERROR"]
    assert {e["event"] for e in errors} == {"notification_failed", "http_request"}
    for entry in errors:
        assert entry["request_id"] == "req-p12-down"
        assert entry["error_type"] == "integration"
        assert entry["reason"] == "notification_service_unavailable"


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ({**VALID_PAYLOAD, "petal_width": 99}, "feature_out_of_range"),
        ({"sepal_length": "abc"}, "invalid_request"),
    ],
)
def test_user_errors_are_marked_as_user(client, caplog, payload, reason):
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    client.post("/predict", json=payload)

    access = [e for e in json_logs(caplog) if e["event"] == "http_request"][0]
    assert access["level"] == "ERROR"
    assert access["error_type"] == "user"
    assert access["reason"] == reason
    assert "abc" not in caplog.text  # пользовательский ввод в журнал не попадает


# --- метрики -----------------------------------------------------------------


def test_metrics_endpoint_uses_prometheus_format(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "# TYPE api_http_requests_total counter" in response.text
    assert "# TYPE api_http_request_duration_seconds histogram" in response.text


def test_request_counter_increases(client):
    labels = dict(service="prediction-service", route="/predict", method="POST", status_class="2xx")
    before = metric(client, "api_http_requests_total", **labels)
    duration_before = metric(
        client, "api_http_request_duration_seconds_count",
        service="prediction-service", route="/predict", method="POST",
    )

    client.post("/predict", json=VALID_PAYLOAD)

    assert metric(client, "api_http_requests_total", **labels) == before + 1
    assert metric(
        client, "api_http_request_duration_seconds_count",
        service="prediction-service", route="/predict", method="POST",
    ) == duration_before + 1


def test_integration_failure_increases_5xx(client, notification_service):
    labels = dict(service="prediction-service", route="/predict", method="POST", status_class="5xx")
    before = metric(client, "api_http_requests_total", **labels)
    notification_service.mode = "down"

    client.post("/predict", json=VALID_PAYLOAD)

    assert metric(client, "api_http_requests_total", **labels) == before + 1


def test_labels_contain_no_unique_values(client):
    body = client.post(
        "/predict", json=VALID_PAYLOAD, headers={"X-Request-ID": "req-unique-555"}
    ).json()
    client.get("/static/no-such-file-req-unique-555.js")

    text = client.get("/metrics").text
    label_lines = [line for line in text.splitlines() if "{" in line and not line.startswith("#")]
    assert label_lines
    for line in label_lines:
        assert "req-unique-555" not in line
        assert body["notification_id"] not in line
