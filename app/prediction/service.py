"""Прикладная логика предсказания: модель, затем уведомление.

Endpoint ``POST /predict`` проверяет HTTP-запрос и вызывает
``predict_and_notify()``. Здесь собирается сценарий целиком: получить класс
от модели, подготовить текст сообщения и передать его модулю уведомлений.
Модуль уведомлений получает готовые данные и не знает ни про модель, ни про
HTTP.

Каталог уведомлений берётся из конфигурации (``src/config.py``,
переменная окружения ``NOTIFICATIONS_DIR``), а не задаётся внутри endpoint.
"""

import uuid

from app.notifications import NotificationService
from src.config import FEATURE_COLUMNS, notifications_dir
from src.model_service import service as model_service


def get_notification_service() -> NotificationService:
    """Модуль уведомлений, настроенный на каталог из конфигурации."""
    return NotificationService(notifications_dir())


def new_notification_id() -> str:
    """Идентификатор уведомления: UUID4 в hex — только [0-9a-f], 32 символа."""
    return uuid.uuid4().hex


def format_prediction_message(features: dict, prediction: dict) -> str:
    """Текст уведомления о готовом предсказании."""
    values = ", ".join(f"{name}={features[name]:g}" for name in FEATURE_COLUMNS)
    return (
        f"Предсказание готово: класс {prediction['class_id']} "
        f"({prediction['class_name']}).\n"
        f"Признаки: {values}."
    )


def predict_and_notify(
    features: dict, notifier: NotificationService | None = None
) -> dict:
    """Предсказывает класс и создаёт уведомление о результате.

    Уведомление создаётся только после успешного предсказания: если модель
    недоступна, исключение ``ModelNotReady`` уходит вызывающему коду и файл
    не появляется.
    """
    prediction = model_service.predict_one([features[name] for name in FEATURE_COLUMNS])

    notifier = notifier or get_notification_service()
    notification = notifier.create(
        new_notification_id(), format_prediction_message(features, prediction)
    )
    return {**prediction, "notification_id": notification.notification_id}
