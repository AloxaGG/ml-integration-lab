"""Прикладная логика предсказания: модель, затем уведомление.

Endpoint ``POST /predict`` проверяет HTTP-запрос и вызывает
``predict_and_notify()``. Здесь собирается сценарий целиком: получить класс
от модели, подготовить текст сообщения и передать его сервису уведомлений.

С практической работы 11 уведомления — отдельный HTTP-сервис: сообщение
уходит через ``NotificationClient`` (``app/notification_client.py``), адрес и
timeout которого задаются конфигурацией (``NOTIFICATION_URL``,
``NOTIFICATION_TIMEOUT``).
"""

import logging
import uuid

from app.notification_client import NotificationClient, get_notification_client
from src.config import FEATURE_COLUMNS
from app.observability import log_event
from src.model_service import service as model_service

# Пространство имён для UUID5: message_id = uuid5(NAMESPACE, request_id).
MESSAGE_ID_NAMESPACE = uuid.UUID("6f1b8a2e-3c4d-4e5f-8a9b-0c1d2e3f4a5b")


def message_id_for(request_id: str | None) -> str:
    """message_id уведомления для запроса.

    С практики 12 идентификатор выводится из X-Request-ID (UUID5): повтор
    того же запроса (например, retry клиента) даёт тот же message_id, и
    сервис уведомлений отвечает duplicate без второго файла. Без request_id
    создаётся случайный UUID4.
    """
    if request_id:
        return str(uuid.uuid5(MESSAGE_ID_NAMESPACE, request_id))
    return str(uuid.uuid4())


def format_prediction_message(features: dict, prediction: dict) -> str:
    """Текст уведомления о готовом предсказании."""
    values = ", ".join(f"{name}={features[name]:g}" for name in FEATURE_COLUMNS)
    return (
        f"Предсказание готово: класс {prediction['class_id']} "
        f"({prediction['class_name']}).\n"
        f"Признаки: {values}."
    )


def predict_and_notify(
    features: dict,
    client: NotificationClient | None = None,
    request_id: str | None = None,
) -> dict:
    """Предсказывает класс и отправляет уведомление о результате.

    Уведомление отправляется только после успешного предсказания. Ошибки
    сервиса уведомлений (``NotificationServiceError``) передаются вызывающему
    коду: уведомление — обязательная часть сценария.
    """
    prediction = model_service.predict_one([features[name] for name in FEATURE_COLUMNS])

    client = client or get_notification_client()
    message_id = message_id_for(request_id)
    delivery = client.send(
        message_id, format_prediction_message(features, prediction), request_id=request_id
    )
    if delivery["status"] == "duplicate":
        log_event(logging.WARNING, "notification_duplicate", message_id=message_id)
    else:
        log_event(logging.INFO, "notification_sent", message_id=message_id)
    return {
        **prediction,
        "notification_id": message_id,
        "notification_status": delivery["status"],
    }
