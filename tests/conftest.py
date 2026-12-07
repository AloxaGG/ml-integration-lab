"""Общие фикстуры тестов.

Модель обучается один раз за сессию во временный каталог: тесты не зависят от
наличия `models/model.pkl` в репозитории и не переобучают модель в каждом файле.
Пути импорта задаются в `pytest.ini` (pythonpath), а не правкой sys.path.
"""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

import train
from app.api import app
from app.notification_client import NotificationClient
from src.model_service import service


class FakeNotificationService:
    """Сервис уведомлений внутри теста: тот же контракт, что у настоящего.

    Работает через httpx.MockTransport, поэтому настоящий HTTP-клиент
    приложения выполняет запрос целиком, но без сети и второго процесса.
    Режим ``mode`` моделирует отказы: down — соединение не установлено,
    timeout — нет ответа, error — ответ 500, not_ready — сервис жив, но
    хранилище недоступно (503 на /ready и /notifications).
    """

    def __init__(self):
        self.requests = []
        self.ready_calls = []
        self.messages = {}
        self.mode = "ok"

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.mode == "down":
            raise httpx.ConnectError("connection refused", request=request)
        if self.mode == "timeout":
            raise httpx.ReadTimeout("timed out", request=request)
        if request.method == "GET" and request.url.path == "/ready":
            self.ready_calls.append(dict(request.headers))
            if self.mode == "not_ready":
                return httpx.Response(503, json={"status": "not_ready", "reason": "storage_unavailable"})
            return httpx.Response(200, json={"status": "ready"})

        body = json.loads(request.content)
        self.requests.append(
            {"method": request.method, "path": request.url.path, "json": body,
             "headers": dict(request.headers)}
        )
        if self.mode == "error":
            return httpx.Response(500, json={"detail": "internal error"})
        if self.mode == "not_ready":
            return httpx.Response(
                503, json={"status": "error", "reason": "storage_unavailable", "detail": "..."}
            )

        message_id = body["message_id"]
        filename = f"{message_id}.txt"
        if message_id in self.messages:
            if self.messages[message_id] == body["text"]:
                return httpx.Response(
                    200, json={"status": "duplicate", "message_id": message_id, "filename": filename}
                )
            return httpx.Response(409, json={"status": "conflict", "detail": "conflict"})
        self.messages[message_id] = body["text"]
        return httpx.Response(
            201, json={"status": "created", "message_id": message_id, "filename": filename}
        )


@pytest.fixture(autouse=True)
def notification_service(monkeypatch):
    """Каждый тест получает свой фейковый сервис уведомлений."""
    fake = FakeNotificationService()
    client = NotificationClient(
        "http://notify.test", timeout=1.0, transport=httpx.MockTransport(fake.handler)
    )
    monkeypatch.setattr("app.prediction.service.get_notification_client", lambda: client)
    return fake


@pytest.fixture(scope="session")
def trained_model_path(tmp_path_factory):
    """Обучает модель один раз и возвращает путь к сохраненному артефакту."""
    path = tmp_path_factory.mktemp("models") / "model.pkl"
    model, accuracy = train.train_model()
    assert 0.0 <= accuracy <= 1.0
    train.save_model(model, path)
    return path


@pytest.fixture
def model_service(trained_model_path):
    """Переключает сервис на тестовый артефакт и возвращает его."""
    original_path, original_model = service._path, service._model
    service._path, service._model = trained_model_path, None
    yield service
    service._path, service._model = original_path, original_model


@pytest.fixture
def client(model_service):
    """TestClient с сервисом, настроенным на тестовый артефакт модели."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client_without_model(tmp_path):
    """TestClient, у которого артефакт модели отсутствует."""
    original_path, original_model = service._path, service._model
    service._path, service._model = tmp_path / "no_such_model.pkl", None
    with TestClient(app) as test_client:
        yield test_client
    service._path, service._model = original_path, original_model
