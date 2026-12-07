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

# Каталог текстовых файлов уведомлений (практика 10). Значение по умолчанию —
# var/notifications/ в корне проекта; переопределяется переменной окружения
# NOTIFICATIONS_DIR (например, в контейнере или в тестах).
DEFAULT_NOTIFICATIONS_DIR = PROJECT_ROOT / "var" / "notifications"


def notifications_dir() -> Path:
    """Каталог уведомлений: NOTIFICATIONS_DIR из окружения или значение по умолчанию."""
    env_value = os.getenv("NOTIFICATIONS_DIR")
    return Path(env_value) if env_value else DEFAULT_NOTIFICATIONS_DIR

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
