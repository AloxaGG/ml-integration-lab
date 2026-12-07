"""Пути и параметры проекта.

Все пути вычисляются от корня репозитория, а не от текущего рабочего каталога,
поэтому скрипты дают одинаковый результат при запуске из любого места.
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "model.pkl"
SAMPLE_PATH = PROJECT_ROOT / "data_sample" / "sample.csv"

# Сервис уведомлений (практика 11) — отдельный HTTP-сервис. Адрес и timeout
# задаются переменными окружения NOTIFICATION_URL и NOTIFICATION_TIMEOUT;
# значения по умолчанию подходят для локального запуска двух процессов.
DEFAULT_NOTIFICATION_URL = "http://127.0.0.1:8021"
DEFAULT_NOTIFICATION_TIMEOUT = 2.0
# Проверка готовности сервиса уведомлений (практика 13) — короче основного
# вызова: /ready опрашивается часто и не должен зависать.
DEFAULT_NOTIFICATION_READY_TIMEOUT = 1.0


def notification_url() -> str:
    """Базовый адрес сервиса уведомлений."""
    return os.getenv("NOTIFICATION_URL") or DEFAULT_NOTIFICATION_URL


def notification_timeout() -> float:
    """Timeout HTTP-вызова сервиса уведомлений в секундах."""
    return float(os.getenv("NOTIFICATION_TIMEOUT") or DEFAULT_NOTIFICATION_TIMEOUT)


def notification_ready_timeout() -> float:
    """Timeout запроса GET /ready сервиса уведомлений в секундах."""
    return float(
        os.getenv("NOTIFICATION_READY_TIMEOUT") or DEFAULT_NOTIFICATION_READY_TIMEOUT
    )


# Уровень JSON-журнала сервиса (практика 12): DEBUG, INFO, WARNING, ERROR.
SERVICE_NAME = "prediction-service"


def log_level() -> str:
    return os.getenv("LOG_LEVEL") or "INFO"

# Признаки входного объекта: порядок столбцов задает интерфейс компонента
# и совпадает с порядком признаков в наборе Iris.
FEATURE_COLUMNS = (
    "sepal_length",
    "sepal_width",
    "petal_length",
    "petal_width",
)

# Формат вывода предсказания: text — строки key=value, json — один JSON-объект
OUTPUT_FORMATS = ("text", "json")
DEFAULT_OUTPUT_FORMAT = "text"

# Гиперпараметры обучения
TEST_SIZE = 0.25
RANDOM_STATE = 42
MAX_ITER = 300

# Имена классов Iris в порядке меток 0, 1, 2
TARGET_NAMES = ("setosa", "versicolor", "virginica")
