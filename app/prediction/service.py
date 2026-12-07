"""Прикладная логика предсказания: модель, затем уведомление.

Endpoint ``POST /predict`` проверяет HTTP-запрос и вызывает
``predict_and_notify()``. Здесь собирается сценарий целиком: получить класс
от модели, подготовить текст сообщения и передать его сервису уведомлений.

С практической работы 11 уведомления — отдельный HTTP-сервис: сообщение
уходит через ``NotificationClient`` (``app/notification_client.py``), адрес и
timeout которого задаются конфигурацией (``NOTIFICATION_URL``,
``NOTIFICATION_TIMEOUT``).
"""

import uuid

from app.notification_client import NotificationClient, get_notification_client
from src.config import FEATURE_COLUMNS
from src.model_service import service as model_service


def new_message_id() -> str:
    """Идентификатор сообщения: UUID4 в канонической форме."""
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
    features: dict, client: NotificationClient | None = None
) -> dict:
    """Предсказывает класс и отправляет уведомление о результате.

    Уведомление отправляется только после успешного предсказания. Ошибки
    сервиса уведомлений (``NotificationServiceError``) передаются вызывающему
    коду: уведомление — обязательная часть сценария.
    """
    prediction = model_service.predict_one([features[name] for name in FEATURE_COLUMNS])

    client = client or get_notification_client()
    message_id = new_message_id()
    delivery = client.send(message_id, format_prediction_message(features, prediction))
    return {
        **prediction,
        "notification_id": message_id,
        "notification_status": delivery["status"],
    }
