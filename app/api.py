"""FastAPI-приложение: HTTP-интерфейс к сохраненной модели.

Запуск:
    python -m uvicorn app.api:app --port 8020 --no-access-log

Журнал пишется в stdout в формате JSON Lines (app/observability.py), поэтому
стандартный access-лог uvicorn отключается флагом --no-access-log.

Маршруты:
    GET  /         — клиентская страница из static/index.html;
    GET  /health   — процесс жив (соседние сервисы не проверяет);
    GET  /ready    — модель загружена и сервис уведомлений готов (практика 13);
    GET  /features — профиль признаков: допустимые диапазоны и средние значения;
    POST /predict  — проверка объекта по профилю, предсказание класса Iris
                     и отправка уведомления в сервис уведомлений по HTTP;
    GET  /metrics  — метрики в формате Prometheus (практика 12);
    GET  /docs, /openapi.json — документация, которую FastAPI строит по схемам.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.schemas import (
    ErrorResponse,
    FeatureLimits,
    HealthResponse,
    IntegrationErrorResponse,
    ReadyResponse,
    PredictRequest,
    PredictResponse,
    ValidationErrorResponse,
)
from app.notification_client import NotificationServiceError
from app.observability import Metrics, install_observability, log_event, setup_logging
from app.prediction import service as prediction_service
from app.prediction.service import predict_and_notify
from src.config import PROJECT_ROOT, SERVICE_NAME, log_level
from src.feature_profile import (
    describe_violations,
    get_feature_profile,
    validate_feature_ranges,
)
from src.model_service import ModelNotReady, service

STATIC_DIR = PROJECT_ROOT / "static"
INDEX_PAGE = STATIC_DIR / "index.html"

DESCRIPTION = """
Учебный сервис классификации ирисов.

Модель обучается отдельно командой `python src/train.py` и сохраняется в
`models/model.pkl`. Сервис только загружает готовый артефакт и выполняет
предсказание — обучение внутри запроса не выполняется.

Перед предсказанием значения признаков проверяются по профилю обучающего
набора (`GET /features`): объект за пределами известных диапазонов
отклоняется с кодом 422 и не доходит до модели.

После успешного предсказания сервис передаёт сообщение отдельному сервису
уведомлений (`POST /notifications`, адрес — `NOTIFICATION_URL`). Идентификатор
сообщения возвращается в поле `notification_id`. Если сервис уведомлений
недоступен, ответ — 502 с кодом причины: это интеграционная ошибка, а не
ошибка входных данных.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Готовит сервис к работе: модель и профиль признаков считаются один раз.

    Если артефакта модели нет, сервис все равно поднимается: /health покажет
    model_ready=false, а /predict вернет 503 с понятным сообщением. Профиль
    признаков от модели не зависит, поэтому /features работает всегда.
    """
    get_feature_profile()
    try:
        service.load()
    except ModelNotReady:
        pass
    yield


app = FastAPI(
    title="ML Integration API",
    description=DESCRIPTION,
    version="1.3.0",
    lifespan=lifespan,
)

setup_logging(SERVICE_NAME, log_level())
metrics = Metrics(SERVICE_NAME)
install_observability(app, metrics)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Единый формат ответа 422 для ошибок Pydantic и проверки по профилю.

    Клиент получает читаемое поле `detail` для показа пользователю и
    машиночитаемый список `errors` с подробностями по каждому полю.
    """
    request.state.reason = "invalid_request"
    errors = exc.errors()
    messages = []
    for error in errors:
        field = ".".join(str(part) for part in error["loc"][1:]) or "тело запроса"
        messages.append(f"{field}: {error['msg']}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "detail": "Некорректный запрос: " + "; ".join(messages),
            "errors": jsonable_errors(errors),
        },
    )


def jsonable_errors(errors: list) -> list:
    """Убирает из ошибок Pydantic несериализуемые значения (например, исключения)."""
    cleaned = []
    for error in errors:
        item = {key: value for key, value in error.items() if key != "ctx"}
        item["loc"] = list(item.get("loc", []))
        cleaned.append(item)
    return cleaned


@app.get(
    "/",
    summary="Клиентская страница",
    tags=["ui"],
    response_class=FileResponse,
    responses={200: {"content": {"text/html": {}}, "description": "HTML-страница"}},
)
def index() -> FileResponse:
    """Отдает страницу проверки признаков с того же приложения."""
    if not INDEX_PAGE.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"страница не найдена: {INDEX_PAGE}",
        )
    return FileResponse(INDEX_PAGE, media_type="text/html")


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Состояние сервиса",
    tags=["service"],
)
def health() -> HealthResponse:
    """Процесс жив и отвечает. Всегда 200, пока приложение работает.

    Не обращается к сервису уведомлений: его недоступность ухудшает
    готовность (/ready), но не делает процесс «мёртвым» — перезапуск
    сервиса предсказаний её бы не исправил.
    """
    return HealthResponse(status="ok", model_ready=service.is_ready())


@app.get(
    "/ready",
    response_model=ReadyResponse,
    summary="Готовность к обслуживанию POST /predict",
    tags=["service"],
    responses={503: {"model": ReadyResponse, "description": "Обязательная зависимость недоступна"}},
)
def ready(http_request: Request):
    """Проверяет обязательные зависимости POST /predict без побочных эффектов.

    - модель: артефакт загружен или доступен на диске;
    - сервис уведомлений: GET /ready с явным коротким timeout
      (NOTIFICATION_READY_TIMEOUT), сообщение при этом не отправляется.

    При отказе — 503 с коротким кодом причины; подробности только в журнале.
    """
    checks = {"model": "ok" if service.is_ready() else "model_not_ready"}
    try:
        prediction_service.get_notification_client().check_ready()
        checks["notification_service"] = "ok"
    except NotificationServiceError as error:
        checks["notification_service"] = error.reason
        log_event(
            logging.WARNING,
            "readiness_failed",
            reason=error.reason,
            upstream_status=error.status_code,
            upstream_reason=error.upstream_reason,
        )

    failed = [value for value in checks.values() if value != "ok"]
    if failed:
        http_request.state.error_type = "system" if checks["model"] != "ok" else "integration"
        http_request.state.reason = failed[0]
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "reason": failed[0], "checks": checks},
        )
    return ReadyResponse(status="ready", checks=checks)


@app.get(
    "/features",
    response_model=dict[str, FeatureLimits],
    summary="Профиль признаков",
    tags=["service"],
)
def features() -> dict:
    """Допустимые границы и средние значения четырех признаков Iris.

    Формат пригоден фронтенду без преобразования: ключ — имя признака,
    значение — объект с полями min, max и mean.
    """
    return get_feature_profile()


@app.post(
    "/predict",
    response_model=PredictResponse,
    summary="Проверка по профилю и предсказание класса Iris",
    tags=["model"],
    responses={
        422: {
            "model": ValidationErrorResponse,
            "description": "Значение вне допустимого диапазона или неверный запрос",
        },
        502: {
            "model": IntegrationErrorResponse,
            "description": "Сервис уведомлений недоступен или отклонил сообщение",
        },
        503: {"model": ErrorResponse, "description": "Модель недоступна"},
    },
)
def predict(request: PredictRequest, http_request: Request):
    """Проверяет объект по профилю признаков и предсказывает класс.

    Значения за границами профиля отклоняются до обращения к модели: сервис
    возвращает 422 с именем признака, переданным значением и границами.
    """
    violations = validate_feature_ranges(request.model_dump())
    if violations:
        http_request.state.reason = "feature_out_of_range"
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": describe_violations(violations), "errors": violations},
        )

    try:
        result = predict_and_notify(
            request.model_dump(), request_id=http_request.state.request_id
        )
    except ModelNotReady as error:
        http_request.state.reason = "model_not_ready"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error
    except NotificationServiceError as error:
        http_request.state.error_type = "integration"
        http_request.state.reason = error.reason
        log_event(
            logging.ERROR,
            "notification_failed",
            error_type="integration",
            reason=error.reason,
            upstream_status=error.status_code,
            upstream_reason=error.upstream_reason,
        )
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={
                "detail": f"Интеграционная ошибка: {error}",
                "error_type": "integration",
                "reason": error.reason,
            },
        )
    log_event(
        logging.INFO,
        "prediction_completed",
        class_id=result["class_id"],
        notification_status=result["notification_status"],
    )
    return PredictResponse(**result)
