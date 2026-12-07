"""Модуль уведомлений: одно уведомление — один текстовый файл.

Модуль ничего не знает про HTTP, модель и предсказания. Он получает уже
подготовленные данные — идентификатор, текст и (необязательно) получателя —
и сохраняет их в отдельный UTF-8 файл внутри выделенного каталога.

Внешняя доставка (почта, push, SMS) не выполняется: файл в каталоге и есть
результат уведомления.

Защита каталога:
- имя файла строится только из идентификатора: ``<notification_id>.txt``;
  текст сообщения в имени файла не участвует;
- идентификатор проверяется по белому списку символов (латиница, цифры, ``-``
  и ``_``), поэтому ``..``, ``/``, ``\\`` и ``:`` в него попасть не могут;
- дополнительно проверяется, что итоговый путь лежит внутри каталога.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

NOTIFICATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
FILE_SUFFIX = ".txt"


class NotificationError(Exception):
    """Базовая ошибка модуля уведомлений."""


class InvalidNotificationId(NotificationError, ValueError):
    """Идентификатор не подходит для безопасного имени файла."""


class NotificationAlreadyExists(NotificationError):
    """Уведомление с таким идентификатором уже сохранено."""


@dataclass(frozen=True)
class NotificationResult:
    """Результат создания уведомления."""

    notification_id: str
    filename: str
    path: Path
    created: bool


def validate_notification_id(notification_id: str) -> str:
    """Возвращает идентификатор, если он безопасен для имени файла."""
    if not isinstance(notification_id, str) or not NOTIFICATION_ID_PATTERN.fullmatch(
        notification_id
    ):
        raise InvalidNotificationId(
            "идентификатор уведомления должен состоять из 1-64 символов "
            "A-Z, a-z, 0-9, '-' или '_' и начинаться с буквы или цифры"
        )
    return notification_id


def format_notification(
    notification_id: str, text: str, created_at: datetime, recipient: str | None = None
) -> str:
    """Содержимое файла: заголовки «ключ: значение», пустая строка и текст."""
    lines = [
        f"id: {notification_id}",
        f"created_at: {created_at.isoformat(timespec='seconds')}",
    ]
    if recipient:
        lines.append(f"recipient: {recipient}")
    lines.extend(["", text])
    return "\n".join(lines) + "\n"


class NotificationService:
    """Создаёт файлы уведомлений в заданном каталоге."""

    def __init__(self, directory: Path):
        self.directory = Path(directory)

    def file_path(self, notification_id: str) -> Path:
        """Путь к файлу уведомления; выйти за пределы каталога нельзя."""
        validate_notification_id(notification_id)
        path = self.directory / f"{notification_id}{FILE_SUFFIX}"
        if path.resolve().parent != self.directory.resolve():
            raise InvalidNotificationId("путь уведомления выходит за пределы каталога")
        return path

    def create(
        self,
        notification_id: str,
        text: str,
        recipient: str | None = None,
        now: datetime | None = None,
    ) -> NotificationResult:
        """Создаёт файл уведомления и возвращает его имя и путь.

        Файл открывается в режиме ``x``: существующее уведомление не
        перезаписывается, а повтор того же идентификатора даёт ошибку.
        """
        path = self.file_path(notification_id)
        self.directory.mkdir(parents=True, exist_ok=True)
        created_at = now or datetime.now(timezone.utc)
        content = format_notification(notification_id, text, created_at, recipient)
        try:
            with path.open("x", encoding="utf-8", newline="\n") as file:
                file.write(content)
        except FileExistsError as error:
            raise NotificationAlreadyExists(
                f"уведомление {notification_id} уже существует"
            ) from error
        return NotificationResult(
            notification_id=notification_id,
            filename=path.name,
            path=path,
            created=True,
        )
