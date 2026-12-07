"""HTTP-клиент сервиса уведомлений.

Сервис уведомлений — отдельный процесс со своим репозиторием
(https://github.com/AloxaGG/ml-notification-service). Сервис предсказаний
обращается к нему только по HTTP-контракту ``POST /notifications``.

Любой сбой интеграции превращается в ``NotificationServiceError`` с коротким
машиночитаемым кодом причины. API-слой отвечает на него кодом 502 и не выдаёт
сбой соседнего сервиса за ошибку входных данных клиента.

| Ситуация                              | Код причины                        |
| ------------------------------------- | ---------------------------------- |
| соединение не установлено (отказ или  | notification_service_unavailable   |
| таймаут соединения)                   |                                    |
| соединение есть, ответа нет за timeout| notification_timeout               |
| 409: тот же message_id, другой текст  | notification_conflict              |
| другой неуспешный ответ (4xx/5xx)     | notification_service_error         |
"""

import httpx

from src.config import notification_timeout, notification_url


class NotificationServiceError(Exception):
    """Сервис уведомлений не принял сообщение."""

    def __init__(self, reason: str, message: str, status_code: int | None = None):
        super().__init__(message)
        self.reason = reason
        self.status_code = status_code


class NotificationClient:
    """Отправляет сообщения в сервис уведомлений с явным timeout."""

    def __init__(
        self,
        base_url: str,
        timeout: float,
        transport: httpx.BaseTransport | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._transport = transport

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url, timeout=self.timeout, transport=self._transport
        )

    def send(self, message_id: str, text: str, recipient: str | None = None) -> dict:
        """Передаёт сообщение и возвращает ответ сервиса (status, filename)."""
        payload = {"message_id": message_id, "text": text}
        if recipient:
            payload["recipient"] = recipient
        try:
            with self._client() as client:
                response = client.post("/notifications", json=payload)
        except (httpx.ConnectError, httpx.ConnectTimeout) as error:
            # Соединение не установлено. На Windows закрытый порт часто даёт
            # не отказ, а таймаут соединения — для клиента это одно и то же.
            raise NotificationServiceError(
                "notification_service_unavailable", "сервис уведомлений недоступен"
            ) from error
        except httpx.TimeoutException as error:
            raise NotificationServiceError(
                "notification_timeout",
                f"сервис уведомлений не ответил за {self.timeout:g} с",
            ) from error
        except httpx.TransportError as error:
            raise NotificationServiceError(
                "notification_service_unavailable", "сервис уведомлений недоступен"
            ) from error

        if response.status_code in (200, 201):
            return response.json()
        if response.status_code == 409:
            raise NotificationServiceError(
                "notification_conflict",
                "сервис уведомлений отклонил сообщение: message_id уже использован",
                response.status_code,
            )
        raise NotificationServiceError(
            "notification_service_error",
            f"сервис уведомлений ответил кодом {response.status_code}",
            response.status_code,
        )


def get_notification_client() -> NotificationClient:
    """Клиент, настроенный по NOTIFICATION_URL и NOTIFICATION_TIMEOUT."""
    return NotificationClient(notification_url(), notification_timeout())
