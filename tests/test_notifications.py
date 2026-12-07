"""Тесты модуля уведомлений и его вызова после предсказания."""

from datetime import datetime, timezone

import pytest

from app.notifications import (
    InvalidNotificationId,
    NotificationAlreadyExists,
    NotificationService,
)
from app.prediction.service import predict_and_notify

VALID_PAYLOAD = {
    "sepal_length": 5.1,
    "sepal_width": 3.5,
    "petal_length": 1.4,
    "petal_width": 0.2,
}


def test_create_writes_file_with_id_time_and_text(tmp_path):
    notifier = NotificationService(tmp_path)
    moment = datetime(2026, 12, 7, 12, 30, tzinfo=timezone.utc)

    result = notifier.create("order-42", "Предсказание готово", now=moment)

    assert result.created is True
    assert result.filename == "order-42.txt"
    assert result.path == tmp_path / "order-42.txt"
    content = result.path.read_text(encoding="utf-8")
    assert content == (
        "id: order-42\n"
        "created_at: 2026-12-07T12:30:00+00:00\n"
        "\n"
        "Предсказание готово\n"
    )


def test_recipient_is_written_when_given(tmp_path):
    result = NotificationService(tmp_path).create("n1", "текст", recipient="student")

    assert "recipient: student" in result.path.read_text(encoding="utf-8")


def test_message_text_does_not_affect_file_name(tmp_path):
    result = NotificationService(tmp_path).create("n2", "../../секрет.txt")

    assert [item.name for item in tmp_path.iterdir()] == ["n2.txt"]
    assert result.filename == "n2.txt"


def test_directory_is_created_when_missing(tmp_path):
    directory = tmp_path / "var" / "notifications"

    NotificationService(directory).create("n3", "текст")

    assert (directory / "n3.txt").is_file()


@pytest.mark.parametrize(
    "bad_id",
    ["../escape", "..", "a/b", "a\\b", "C:evil", "", "-start", "x" * 65, "id with space"],
)
def test_unsafe_id_is_rejected_and_nothing_is_written(tmp_path, bad_id):
    directory = tmp_path / "notifications"

    with pytest.raises(InvalidNotificationId):
        NotificationService(directory).create(bad_id, "текст")

    assert not directory.exists()
    assert list(tmp_path.iterdir()) == []


def test_existing_notification_is_not_overwritten(tmp_path):
    notifier = NotificationService(tmp_path)
    notifier.create("same", "первый")

    with pytest.raises(NotificationAlreadyExists):
        notifier.create("same", "второй")

    assert "первый" in (tmp_path / "same.txt").read_text(encoding="utf-8")


def test_predict_and_notify_creates_notification(model_service, tmp_path):
    notifier = NotificationService(tmp_path)

    result = predict_and_notify(VALID_PAYLOAD, notifier=notifier)

    assert result["class_name"] == "setosa"
    path = tmp_path / f"{result['notification_id']}.txt"
    content = path.read_text(encoding="utf-8")
    assert "класс 0 (setosa)" in content
    assert "petal_width=0.2" in content


def test_post_predict_creates_file_in_configured_directory(client, notifications_dir):
    response = client.post("/predict", json=VALID_PAYLOAD)

    assert response.status_code == 200
    notification_id = response.json()["notification_id"]
    files = list(notifications_dir.iterdir())
    assert [item.name for item in files] == [f"{notification_id}.txt"]
    content = files[0].read_text(encoding="utf-8")
    assert content.startswith(f"id: {notification_id}\n")
    assert "Предсказание готово: класс 0 (setosa)" in content


def test_rejected_request_creates_no_notification(client, notifications_dir):
    client.post("/predict", json={**VALID_PAYLOAD, "petal_width": 99})

    assert not notifications_dir.exists() or not list(notifications_dir.iterdir())


def test_no_notification_when_model_is_missing(client_without_model, notifications_dir):
    response = client_without_model.post("/predict", json=VALID_PAYLOAD)

    assert response.status_code == 503
    assert not notifications_dir.exists() or not list(notifications_dir.iterdir())
