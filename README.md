# ML Integration Lab

[![CI](https://github.com/AloxaGG/ml-integration-lab/actions/workflows/ci.yaml/badge.svg)](https://github.com/AloxaGG/ml-integration-lab/actions/workflows/ci.yaml)
[![Publish API documentation](https://github.com/AloxaGG/ml-integration-lab/actions/workflows/publish-api-docs.yaml/badge.svg)](https://github.com/AloxaGG/ml-integration-lab/actions/workflows/publish-api-docs.yaml)

Учебный пример по дисциплине «Разработка и интеграция» (магистратура 01.04.02):
путь от исследовательского notebook до ML-сервиса с тестами, контейнером,
интеграционным стендом, CI/CD и опубликованной документацией.

Репозиторий показывает не только итоговый код, но и **процесс**: каждая
практическая работа выполнена в отдельной ветке и влита через pull request с
описанием цели, способа проверки и рисков.

- **Документация API:** <https://aloxagg.github.io/ml-integration-lab/api/>
- **Запуски CI/CD:** [вкладка Actions](https://github.com/AloxaGG/ml-integration-lab/actions)
- **История изменений:** [список pull request](https://github.com/AloxaGG/ml-integration-lab/pulls?q=is%3Apr+is%3Amerged)

## Содержание по практическим работам

| Практика | Что добавлено | Разделы README | Pull request |
| --- | --- | --- | --- |
| 1 | структура проекта, разделение обучения и инференса, пути от корня, smoke-тесты | [Структура](#структура-проекта), [Обучение](#обучение-модели), [Предсказание](#предсказание) | — |
| 2 | параметр `--format text\|json`, работа через ветку, review и разрешение конфликта | [Формат вывода](#формат-вывода), [Внесение изменений](#внесение-изменений) | [#1](https://github.com/AloxaGG/ml-integration-lab/pull/1) |
| 3 | FastAPI-сервис: `/health`, `/predict`, Pydantic-схемы, OpenAPI | [API-сервис](#api-сервис) | [#2](https://github.com/AloxaGG/ml-integration-lab/pull/2) |
| 4 | тесты модульные, API, негативные и интеграционные | [Тестирование](#тестирование) | [#3](https://github.com/AloxaGG/ml-integration-lab/pull/3) |
| 5 | `Dockerfile`, `.dockerignore`, запуск в контейнере | [Запуск в Docker](#запуск-в-docker) | [#4](https://github.com/AloxaGG/ml-integration-lab/pull/4) |
| 6 | `compose.yaml`: API + клиент, сеть, healthcheck, bind mount | [Интеграционный стенд](#интеграционный-стенд-docker-compose) | [#5](https://github.com/AloxaGG/ml-integration-lab/pull/5) |
| 7 | CI: проверки, тесты и сборка образа | [CI/CD](#cicd) | [#6](https://github.com/AloxaGG/ml-integration-lab/pull/6) |
| 8 | workflow доставки в режиме dry run и откат | [Доставка (dry run)](#доставка-dry-run) | [#7](https://github.com/AloxaGG/ml-integration-lab/pull/7) |
| 9 | автоматическая публикация Swagger UI | [Документация API](#документация-api-опубликованная) | [#8](https://github.com/AloxaGG/ml-integration-lab/pull/8) |
| Предзачётная | профиль признаков `GET /features`, ранняя валидация, страница на `GET /` | [Профиль признаков](#профиль-признаков-и-ранняя-валидация), [Клиентская страница](#клиентская-страница) | [#11](https://github.com/AloxaGG/ml-integration-lab/pull/11) |
| 10 | модуль уведомлений: файл в `var/notifications/` после успешного предсказания | [Уведомления](#уведомления) | [#12](https://github.com/AloxaGG/ml-integration-lab/pull/12) |
| 11 | отдельный HTTP-сервис уведомлений ([ml-notification-service](https://github.com/AloxaGG/ml-notification-service)), клиент с timeout, ошибка 502 | [Уведомления](#уведомления) | [#13](https://github.com/AloxaGG/ml-integration-lab/pull/13) |
| 12 | JSON-журнал, `X-Request-ID` между сервисами, `GET /metrics` | [Наблюдаемость](#наблюдаемость-журналы-и-метрики) | [#14](https://github.com/AloxaGG/ml-integration-lab/pull/14) |
| 13 | `GET /ready`, учебный отказ хранилища, диагностика по health, журналам и метрикам | [Контроль состояния](#контроль-состояния-health-и-readiness) | [#15](https://github.com/AloxaGG/ml-integration-lab/pull/15) |
| 14 | Ansible-playbook: сеть, том и два контейнера `ri-*-p14` из управляющего контейнера | [Развёртывание с Ansible](#развёртывание-с-ansible) | [#16](https://github.com/AloxaGG/ml-integration-lab/pull/16) |
| 15 | роли `runtime`/`notify`/`predict`, `group_vars`, Jinja2-шаблон `notify.env` через `env_file`, среда `ri-*-p15` | [Развёртывание с Ansible](#развёртывание-с-ansible) | [#17](https://github.com/AloxaGG/ml-integration-lab/pull/17) |
| 16 | манифесты `k8s/`: Namespace `ri-p16`, Deployment и ClusterIP Service для двух сервисов, kind-кластер `ri-lab` | [Kubernetes](#kubernetes) | [#18](https://github.com/AloxaGG/ml-integration-lab/pull/18) |
| 17 | ConfigMap `ri-predict-config` через `envFrom`, PVC `ri-notify-data` на `/app/var`, readiness `/ready` и liveness `/health` | [Kubernetes](#kubernetes) | [#19](https://github.com/AloxaGG/ml-integration-lab/pull/19) |

## Быстрый старт

```bash
git clone https://github.com/AloxaGG/ml-integration-lab.git
cd ml-integration-lab
python -m venv .venv && .venv/Scripts/Activate.ps1   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

pytest                                   # 89 passed
python src/train.py                      # обучение модели -> models/model.pkl
python -m uvicorn app.api:app --reload   # сервис на http://127.0.0.1:8000
```

Подробности по каждому шагу — в разделах ниже.

## Цель проекта

Преобразовать исследовательский ML-код (notebook) в минимальный инженерный
проект, пригодный для дальнейшей интеграции в программную систему.

Прикладная задача модели — классификация ирисов (набор Iris, 4 числовых
признака, 3 класса) с помощью логистической регрессии. Проект разделяет два
независимых сценария:

- **обучение** — `src/train.py` обучает модель и сохраняет артефакт на диск;
- **инференс** — `src/predict.py` загружает *уже сохраненный* артефакт и
  предсказывает класс для одного объекта из CSV.

## Исходная заготовка (практика 1)

Исходником послужила выданная преподавателем заготовка `starter_ml.ipynb`
(получена в виде ZIP-архива вместе с `sample.csv` и `requirements-starter.txt`).
В ней загрузка данных, обучение, сохранение модели и предсказание находились в
одном notebook.

Перед добавлением в репозиторий notebook был проверен и очищен: удалены
результаты выполнения ячеек и счетчики запусков. Секретов, персональных данных
и абсолютных локальных путей в исходнике не обнаружено, поэтому копия
безопасна и хранится в Git как `notebooks/source_experiment.ipynb`. Этот файл
сохранен как исторический исходник и **не используется** рабочим кодом.

Обнаруженные в заготовке инженерные недостатки и что с ними сделано:

| Недостаток исходника | Решение в проекте |
| --- | --- |
| Обучение и инференс в одном файле | Разделены на `src/train.py` и `src/predict.py` |
| Пути к `model.pkl` и `sample.csv` зависят от текущего рабочего каталога (запуск не из корня падал с `FileNotFoundError`) | Пути вычисляются от корня репозитория в `src/config.py` |
| Входной формат не оформлен как интерфейс | Список и порядок признаков зафиксированы в `config.FEATURE_COLUMNS`, столбцы проверяются при чтении |
| Нет обработки ошибок | Понятные сообщения и код возврата 1 вместо трассировки стека |
| Нет тестов и документации | Добавлены `tests/test_predict.py` и этот README |
| Временное имя файла зависимостей | Итоговый `requirements.txt` |

## Структура проекта

```text
ml-integration-lab/
├── README.md                          # документация проекта
├── .gitignore                         # окружения, кэши, артефакты, файлы IDE
├── .dockerignore                      # что не попадает в контекст сборки образа
├── Dockerfile                         # образ API-сервиса
├── pytest.ini                         # конфигурация тестов
├── compose.yaml                       # интеграционный стенд: notify + api + client
├── docs/                              # исходники сайта документации
│   ├── index.html                     # стартовая страница
│   └── api/                           # Swagger UI и его локальные файлы
├── scripts/
│   └── export_openapi.py              # экспорт схемы из app.openapi()
├── requirements.txt                   # зафиксированные зависимости
├── client/                            # клиентский компонент стенда
│   ├── Dockerfile                     # отдельный образ клиента
│   ├── requirements.txt               # зависимости клиента (requests)
│   └── client.py                      # POST /predict и сохранение ответа
├── results/                           # сюда клиент кладет prediction.json
├── static/
│   └── index.html                     # клиентская страница, отдается по GET /
├── notebooks/
│   ├── source_experiment.ipynb        # безопасная копия исходной заготовки
│   ├── source_experiment_updated.ipynb # эксперимент: построение профиля признаков
│   └── new_functionality.ipynb        # эксперимент: проверка объекта по профилю
├── data_sample/
│   └── sample.csv                     # один тестовый объект Iris
├── models/
│   └── model.pkl                      # артефакт обучения (в Git не хранится)
├── app/
│   ├── __init__.py                    # пакет HTTP-слоя
│   ├── api.py                         # FastAPI-приложение: /, /health, /features, /predict
│   ├── schemas.py                     # Pydantic-схемы запроса и ответа
│   ├── notification_client.py         # HTTP-клиент сервиса уведомлений
│   ├── observability.py               # X-Request-ID, JSON-журнал, метрики Prometheus
│   └── prediction/
│       └── service.py                 # прикладная логика: модель, затем уведомление
├── src/
│   ├── __init__.py                    # пакет прикладного слоя
│   ├── config.py                      # пути и параметры проекта
│   ├── dataset.py                     # единый источник обучающего набора
│   ├── train.py                       # обучение и сохранение модели
│   ├── model_service.py               # загрузка артефакта и предсказание
│   ├── feature_profile.py             # профиль признаков и проверка границ
│   └── predict.py                     # CLI: загрузка модели и предсказание
└── tests/
    ├── conftest.py                    # общие фикстуры: модель, TestClient
    ├── test_feature_profile.py        # модульные тесты профиля и валидации
    ├── test_model_service.py          # модульные тесты прикладного слоя
    ├── test_api.py                    # тесты HTTP-маршрутов и валидации
    ├── test_notification_client.py    # HTTP-клиент уведомлений и ошибки интеграции
    ├── test_observability.py          # X-Request-ID, JSON-журнал, /metrics
    ├── test_readiness.py              # /health, /ready, отказ сервиса уведомлений
    └── test_predict.py                # smoke-тесты CLI-сценария
```

`models/model.pkl` намеренно исключен из репозитория: это воспроизводимый
артефакт, который создается командой `python src/train.py`.

## Установка

```bash
git clone https://github.com/AloxaGG/ml-integration-lab.git
cd ml-integration-lab
python -m venv .venv
```

Активация окружения:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# Linux/macOS
source .venv/bin/activate
```

Установка зависимостей:

```bash
pip install -r requirements.txt
```

## Обучение модели

```bash
python src/train.py
```

Скрипт загружает набор Iris, делит его на обучающую и отложенную выборки
(75/25, `random_state=42`), обучает логистическую регрессию, печатает accuracy
и сохраняет модель в `models/model.pkl`.

Ожидаемый вывод:

```text
accuracy=0.947
model_saved=...\ml-integration-lab\models\model.pkl
```

Значение accuracy может незначительно отличаться при других версиях библиотек.

Необязательный аргумент: `--model-path PATH` — сохранить модель в другой файл.

## Предсказание

```bash
python src/predict.py
```

Скрипт загружает сохраненную модель (**не обучая ее заново**), читает первую
строку `data_sample/sample.csv` и печатает предсказанный класс.

Ожидаемый вывод:

```text
predicted_class=0
predicted_name=setosa
```

Если модель еще не обучена, скрипт завершится с кодом 1 и напечатает в stderr
сообщение:

```text
error: файл модели не найден: ...\models\model.pkl. Сначала выполните: python src/train.py
```

Необязательные аргументы:

- `--model-path PATH` — путь к другому артефакту модели (например, сохраненному
  командой `python src/train.py --model-path PATH`);
- `--input PATH` — другой CSV-файл с одним объектом (формат описан ниже);
- `--format {text,json}` — формат вывода результата (по умолчанию `text`).

### Формат вывода

По умолчанию (`--format text`) результат печатается двумя строками
`ключ=значение` — так его удобно читать человеку. Для интеграции с другими
программами используйте `--format json`: весь вывод — один JSON-объект с теми
же полями.

```bash
python src/predict.py --format json
```

```json
{"predicted_class": 0, "predicted_name": "setosa"}
```

Ошибки (нет модели, нет входного файла, некорректные данные) всегда
печатаются в stderr, так что в stdout попадает только результат. В режиме
`json` ошибка тоже выводится JSON-объектом с ключом `error` (не-ASCII символы
экранируются как `\uXXXX`), а код возврата равен 1:

```json
{"error": "файл модели не найден: ..."}
```

Недопустимое значение (например, `--format xml`) отклоняется до загрузки
модели: скрипт печатает список допустимых форматов и завершается с кодом 2.

Формат входного CSV (заголовок обязателен, читается первая строка данных):

```csv
sepal_length,sepal_width,petal_length,petal_width
5.1,3.5,1.4,0.2
```

## API-сервис

Тот же компонент доступен по HTTP. Приложение FastAPI объявлено в
[`app/api.py`](app/api.py), схемы запроса и ответа — в
[`app/schemas.py`](app/schemas.py), а загрузка модели и предсказание вынесены
в [`src/model_service.py`](src/model_service.py): HTTP-слой не знает, как
устроена модель, и не умеет её обучать.

Запуск сервиса (модель должна быть обучена заранее):

```bash
python src/train.py
python -m uvicorn app.api:app --reload
```

Сервис поднимается на `http://127.0.0.1:8000`. Модель загружается один раз при
старте приложения, а не на каждый запрос.

### GET /health

Состояние сервиса и готовность модели:

```bash
curl http://127.0.0.1:8000/health
```

```json
{"status":"ok","model_ready":true}
```

Если артефакт модели не найден, сервис всё равно запускается, но возвращает
`"model_ready": false`, а `/predict` отвечает кодом 503.

### POST /predict

Принимает признаки одного объекта и возвращает класс:

```bash
curl -X POST http://127.0.0.1:8000/predict   -H "Content-Type: application/json"   -d '{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2}'
```

```json
{"class_id":0,"class_name":"setosa","notification_id":"d290f1ee-6c54-4b01-90e6-d701748f0851","notification_status":"created"}
```

`notification_id` — `message_id` уведомления, отправленного сервису
уведомлений, `notification_status` — его ответ; см. раздел
[«Уведомления»](#уведомления).

Запрос проходит две проверки. Сначала Pydantic проверяет схему: все четыре
поля обязательны и должны быть числами больше нуля. Затем значения сверяются с
профилем признаков — подробности в разделе
[«Профиль признаков и ранняя валидация»](#профиль-признаков-и-ранняя-валидация).
Обе проверки отвечают кодом **422** в одинаковом формате, приложение при этом
не падает:

```json
{
  "detail": "Некорректный запрос: petal_width: Field required",
  "errors": [{"type": "missing", "loc": ["body", "petal_width"], "msg": "Field required"}]
}
```

| Код ответа | Когда возникает |
| --- | --- |
| 200 | запрос корректен, предсказание выполнено, уведомление принято сервисом уведомлений |
| 502 | сервис уведомлений недоступен или отклонил сообщение (интеграционная ошибка) |
| 422 | ошибка схемы (нет поля, неверный тип, значение ≤ 0) или значение вне профиля признаков |
| 503 | артефакт модели недоступен, нужно выполнить `python src/train.py` |

### Документация

FastAPI строит описание API по тем же Pydantic-схемам:

- `http://127.0.0.1:8000/docs` — Swagger UI;
- `http://127.0.0.1:8000/openapi.json` — машиночитаемая схема OpenAPI 3.1.

### Путь к модели

Артефакт берётся из переменной окружения `MODEL_PATH`, а если она не задана —
из `src/config.py` (`models/model.pkl`). Это нужно для запуска в контейнере:

```bash
MODEL_PATH=/app/models/model.pkl python -m uvicorn app.api:app
```

## Профиль признаков и ранняя валидация

Сервис сообщает пользователю допустимые диапазоны признаков и отклоняет заведомо
невозможные значения **до** обращения к модели. Контракт становится прозрачным:
клиент заранее знает границы, а модель не получает данные, по которым не училась.

Профиль — это минимум, максимум и среднее по каждому признаку обучающего набора
Iris. Он вычисляется один раз при старте приложения и дальше берётся из кеша
([`src/feature_profile.py`](src/feature_profile.py)). Данные берутся из
[`src/dataset.py`](src/dataset.py) — из того же места, что и обучение модели,
поэтому профиль не может разойтись с тем, на чём модель училась; за этим следят
тесты `test_profile_is_built_from_the_training_dataset` и
`test_profile_bounds_cover_every_training_object`. Код перенесён из
экспериментов `notebooks/source_experiment_updated.ipynb` (построение профиля) и
`notebooks/new_functionality.ipynb` (проверка объекта) — ноутбуки сохранены как
воспроизводимые эксперименты, бизнес-логика живёт в модулях проекта.

### Маршруты

| Метод и путь | Назначение | Успешный ответ |
| --- | --- | --- |
| `GET /` | клиентская страница из `static/index.html` | HTML |
| `GET /health` | готовность сервиса и модели | `status`, `model_ready` |
| `GET /features` | профиль четырёх признаков | `{признак: {min, max, mean}}` |
| `POST /predict` | проверка по профилю и прогноз | `class_id`, `class_name` |

### GET /features

```bash
curl http://127.0.0.1:8000/features
```

```json
{
  "sepal_length": {"min": 4.3, "max": 7.9, "mean": 5.843333333333334},
  "sepal_width":  {"min": 2.0, "max": 4.4, "mean": 3.0573333333333337},
  "petal_length": {"min": 1.0, "max": 6.9, "mean": 3.7580000000000005},
  "petal_width":  {"min": 0.1, "max": 2.5, "mean": 1.1993333333333336}
}
```

Формат пригоден фронтенду без преобразования: ключ — имя признака, значение —
объект с границами и средним. Маршрут не обращается к модели и работает, даже
если артефакт ещё не обучен.

### Проверка диапазонов в POST /predict

Границы **включительны**: значение, равное `min` или `max`, допустимо. Если хотя
бы один признак выходит за границы, сервис возвращает **422** и не вызывает
модель. В ответе — читаемое сообщение и список всех нарушений сразу:

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":4.0}'
```

```json
{
  "detail": "Значения вне допустимого диапазона: petal_width=4 вне диапазона [0.1; 2.5]",
  "errors": [{"feature": "petal_width", "value": 4.0, "min": 0.1, "max": 2.5}]
}
```

Значение не «подгоняется» к ближайшей границе: молчаливое исправление скрыло бы
ошибку клиента и дало бы прогноз, которого пользователь не запрашивал.

Ошибки схемы (нет поля, неверный тип) отдаются в том же формате, поэтому клиенту
достаточно одного способа разбора:

```json
{
  "detail": "Некорректный запрос: petal_width: Field required",
  "errors": [{"type": "missing", "loc": ["body", "petal_width"], "msg": "Field required"}]
}
```

## Клиентская страница

Страница лежит в [`static/index.html`](static/index.html) и отдаётся тем же
приложением по `GET /`:

```bash
python src/train.py
python -m uvicorn app.api:app --reload
# открыть http://127.0.0.1:8000/
```

Как она работает:

1. при загрузке запрашивает `/features` и `/health`;
2. по профилю заполняет у числовых полей атрибуты `min`, `max` и подсказку со
   средним значением, индикатор вверху показывает состояние сервиса;
3. перед отправкой браузер проверяет значения сам, затем отправляет Ajax-запрос
   на `/predict`;
4. при 422 текст из поля `detail` показывается рядом с формой, при успехе класс
   выводится в отдельной карточке.

Все запросы страницы относительные (`/features`, `/predict`), поэтому она
работает с того же origin, что и API, и **CORS не нужен**.

### Клиентская проверка и серверная — зачем обе

| Проверка | Для чего | Можно ли ей доверять |
| --- | --- | --- |
| В браузере (`min`/`max` у поля, проверка перед отправкой) | удобство: ошибка видна сразу, без сетевого запроса | нет: её можно отключить, обойти через `curl` или изменить код страницы |
| На сервере (`validate_feature_ranges` до вызова модели) | защита контракта и модели от недопустимых данных | да: через неё проходит любой клиент |

Серверная проверка обязательна, клиентская — только дополнение к ней. Браузер
улучшает интерфейс, но решение о допустимости данных принимает сервис.

## Уведомления

После успешного `POST /predict` сервис отправляет уведомление о результате.
Внешняя доставка (почта, push, SMS) не выполняется: уведомление сохраняется
как отдельный текстовый файл.

- **Практика 10** — уведомления были модулем внутри приложения
  (`app/notifications/service.py`, файлы в `var/notifications/`).
- **Практика 11** — модуль вынесен в отдельный HTTP-сервис со своим
  репозиторием: **<https://github.com/AloxaGG/ml-notification-service>**.
  Сервис предсказаний обращается к нему только по HTTP.

### Схема

```text
клиент ──POST /predict──▶ сервис предсказаний ──POST /notifications──▶ сервис уведомлений
                          (этот репозиторий,      (timeout NOTIFICATION_TIMEOUT)  (ml-notification-service,
                           порт 8020 локально)                                    порт 8021 локально)
                                                                                  var/messages/<id>.txt
                                                                                  var/processed_ids.json
```

| Файл | Ответственность |
| --- | --- |
| [`app/api.py`](app/api.py) | HTTP: проверка запроса, коды ответа; 502 при сбое интеграции |
| [`app/prediction/service.py`](app/prediction/service.py) | сценарий: предсказание → текст сообщения → отправка с новым UUID4 `message_id` |
| [`app/notification_client.py`](app/notification_client.py) | HTTP-клиент `POST /notifications` с явным timeout и кодами причин отказа |
| [`src/config.py`](src/config.py) | `NOTIFICATION_URL` (по умолчанию `http://127.0.0.1:8021`) и `NOTIFICATION_TIMEOUT` (2 с) |

### Контракт сервиса уведомлений

```http
POST /notifications
Content-Type: application/json

{"message_id": "d290f1ee-6c54-4b01-90e6-d701748f0851", "text": "Предсказание готово"}
```

| Ситуация | Ответ | Файлы |
| --- | --- | --- |
| первый запрос | 201, `status=created`, имя файла | создаётся один файл |
| повтор того же запроса | 200, `status=duplicate`, имя исходного файла | новый файл не создаётся |
| тот же `message_id`, другой текст | 409 Conflict | новый файл не создаётся |
| `message_id` не UUID | 422 | файлов нет |

### Ошибки интеграции

Сбой сервиса уведомлений — не ошибка входных данных, поэтому `/predict`
отвечает **502 Bad Gateway** (а не 422) с машиночитаемой причиной:

```json
{"detail":"Интеграционная ошибка: сервис уведомлений недоступен","error_type":"integration","reason":"notification_service_unavailable"}
```

| `reason` | Когда |
| --- | --- |
| `notification_service_unavailable` | соединение не установлено (сервис не запущен) |
| `notification_timeout` | соединение есть, но ответа нет за `NOTIFICATION_TIMEOUT` |
| `notification_conflict` | сервис уведомлений ответил 409 |
| `notification_service_error` | другой неуспешный ответ |

### Локальный запуск двух процессов

```bash
# терминал 1 — сервис уведомлений (репозиторий ml-notification-service)
python -m uvicorn app.main:app --port 8021

# терминал 2 — сервис предсказаний (этот репозиторий)
python -m uvicorn app.api:app --port 8020

curl -X POST http://127.0.0.1:8020/predict -H "Content-Type: application/json" \
  -d '{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2}'
# {"class_id":0,"class_name":"setosa","notification_id":"...","notification_status":"created"}
```

В Compose-стенде сервис уведомлений собирается из соседнего каталога
`../ml-notification-service` (переменная `NOTIFY_SERVICE_DIR`), а адрес
задаётся как `http://notify:8001`.

## Наблюдаемость: журналы и метрики

С практики 12 оба сервиса — предсказаний и уведомлений — пишут журнал в
одинаковом формате и отдают метрики Prometheus. Реализация:
[`app/observability.py`](app/observability.py) (такой же модуль в
`ml-notification-service`).

### Контекст запроса

Сервис предсказаний принимает заголовок `X-Request-ID` (если его нет или он
небезопасен — создаёт UUID4), возвращает его в ответе и передаёт в
`POST /notifications`. Сервис уведомлений записывает тот же `request_id` в свой
журнал, поэтому путь одного запроса виден в журналах обоих процессов.

`message_id` уведомления выводится из `request_id` (UUID5): повтор запроса с
тем же `X-Request-ID` даёт тот же `message_id`, и сервис уведомлений отвечает
`duplicate` без второго файла.

### JSON Lines

Каждая запись — одна строка JSON в stdout:

```json
{"timestamp":"2026-12-07T18:24:10.434+00:00","level":"INFO","service":"prediction-service","event":"http_request","request_id":"req-p12-1","method":"POST","path":"/predict","status":200,"duration_ms":6.44}
```

| Уровень | Когда |
| --- | --- |
| `INFO` | завершённый запрос, отправленное уведомление, готовое предсказание |
| `WARNING` | повторный `message_id` без нового файла (`notification_duplicate`) |
| `ERROR` | неуспешная операция; `error_type`: `user` (4xx: неверный ввод, конфликт), `integration` (сбой соседнего сервиса), `system` (нет модели, отказ хранилища), `program` (необработанное исключение) |

В `reason` пишется короткий код (`feature_out_of_range`,
`notification_service_unavailable`, …), а не пользовательский ввод, токены или
текст уведомления. Уровень журнала задаётся `LOG_LEVEL`. Стандартный
access-лог uvicorn отключается флагом `--no-access-log`.

### Метрики (`GET /metrics`)

| Метрика | Сервис | Метки |
| --- | --- | --- |
| `api_http_requests_total` | оба | `service`, `route`, `method`, `status_class` |
| `api_http_request_duration_seconds` (гистограмма) | оба | `service`, `route`, `method` |
| `notification_requests_total` | уведомления | `outcome`: created, duplicate, conflict, error |
| `notification_files_created_total` | уведомления | — |

`route` — шаблон маршрута (`/predict`), а не фактический путь; запросы на
несуществующие пути попадают в `route="unmatched"`. `request_id`,
`message_id`, текст и другие уникальные значения в метки не попадают: каждое
уникальное значение метки создаёт новый временной ряд.

Формат — Prometheus text exposition (`prometheus-client`). Локально сервисы
запускаются на `127.0.0.1`, поэтому `/metrics` доступен только с этого
компьютера:

```bash
python -m uvicorn app.api:app --host 127.0.0.1 --port 8020 --no-access-log
curl -s http://127.0.0.1:8020/metrics | grep api_http_requests_total
```

## Контроль состояния: health и readiness

| Endpoint | Вопрос | Поведение |
| --- | --- | --- |
| `GET /health` | запущен ли процесс и отвечает ли приложение? | всегда 200, пока процесс жив; соседние сервисы не вызывает, файлов не создаёт |
| `GET /ready` | можно ли сейчас обслужить `POST /predict`? | 200, если модель загружена и `GET /ready` сервиса уведомлений вернул 200; иначе 503 с кодом причины |

```json
{"status":"not_ready","reason":"notification_service_not_ready","checks":{"model":"ok","notification_service":"notification_service_not_ready"}}
```

- Недоступность сервиса уведомлений ухудшает **readiness**, но не **health**:
  перезапуск живого процесса предсказаний ничего бы не исправил.
- Проверка соседа — `GET /ready` с явным timeout `NOTIFICATION_READY_TIMEOUT`
  (1 с), сообщение при этом не отправляется.
- В теле 503 только короткие коды (`model_not_ready`,
  `notification_service_unavailable`, `notification_service_not_ready`,
  `notification_timeout`); адреса, пути и stack trace остаются в журнале
  (событие `readiness_failed` с `upstream_status` и `upstream_reason`).

### Учебный отказ и диагностика

Сервис уведомлений поддерживает `NOTIFICATION_STORAGE_MODE=unavailable`: процесс
работает (`/health` 200), но хранилище считается недоступным — `/ready` и
`POST /notifications` отвечают 503 `storage_unavailable`, файлы не пишутся.

```bash
# перезапуск сервиса уведомлений в режиме отказа (PowerShell: $env:NOTIFICATION_STORAGE_MODE="unavailable")
NOTIFICATION_STORAGE_MODE=unavailable python -m uvicorn app.main:app --host 127.0.0.1 --port 8021 --no-access-log
curl -i http://127.0.0.1:8020/health   # 200 — процесс жив
curl -i http://127.0.0.1:8020/ready    # 503 notification_service_not_ready
curl -X POST http://127.0.0.1:8020/predict -H "X-Request-ID: fail-1" ...   # 502
```

Диагностика по трём источникам:

| Источник | Что видно |
| --- | --- |
| health / readiness | оба процесса живы; сервис уведомлений не готов (`storage_unavailable`), поэтому не готов и сервис предсказаний |
| журналы по `request_id` | у предсказаний — `notification_failed` (ERROR, `error_type=integration`, `upstream_status=503`, `upstream_reason=storage_unavailable`); у уведомлений — `notification_failed` (ERROR, `error_type=system`) |
| метрики | растут `notification_requests_total{outcome="error"}` и `status_class="5xx"` у обоих сервисов; `notification_files_created_total` не меняется |

Повтор запроса не помогает: причина — состояние хранилища, а не случайный
сбой сети. Нужно восстановить хранилище (вернуть режим `normal`), после чего
тот же запрос проходит.

## Развёртывание с Ansible

Каталог [`deploy/ansible`](deploy/ansible) описывает желаемое состояние учебной
среды в Docker: сеть, именованный том и два контейнера. Ansible не ставится в
Windows — он работает во временном контейнере `ansible-lab:7`, которому
передаётся сокет Docker хоста.

```text
PowerShell → docker run ansible-lab:7 → /var/run/docker.sock → Docker API
  group_vars/local.yml + notify.env.j2 → generated/notify.env (env_file)
           → сеть ri-p15 → ri-notify-p15  (том ri-notify-data-p15 → /app/var)
                         → ri-predict-p15 (NOTIFICATION_URL=http://ri-notify-p15:8001)
```

```text
deploy/ansible/
  Dockerfile                          образ ansible-lab:7 (ansible-core 2.20.11, community.docker)
  inventory.ini                       только localhost, ansible_connection=local
  site.yml                            роли runtime → notify → predict
  group_vars/local.yml                имена, образы, порты, data_dir, log_level
  generated/                          результат шаблона (в .gitignore)
  roles/runtime/tasks/main.yml        сеть (appends: true) и том
  roles/notify/tasks/main.yml         каталог generated, шаблон, контейнер с env_file
  roles/notify/templates/notify.env.j2
  roles/predict/tasks/main.yml        контейнер предсказаний
```

Задачи ролей ссылаются только на переменные из `group_vars/local.yml`: чтобы
развернуть другую копию, достаточно поменять этот файл. Шаблон формирует
`MESSAGE_DIR`, `PROCESSED_IDS_PATH` и `LOG_LEVEL` — те же имена, что читает
`Settings.from_env()` сервиса уведомлений; оба пути лежат внутри `data_dir`
(`/app/var`), подключённого к тому.

| Среда | Практика | Порты (предсказания / уведомления) | Сеть и том |
| --- | --- | --- | --- |
| `ri-*-p14` | 14, один playbook | 18180 / 18181 | `ri-p14`, `ri-notify-data-p14` |
| `ri-*-p15` | 15, роли | 28080 / 28081 | `ri-p15`, `ri-notify-data-p15` |

Порты 18080/18081 из методички заменены на 18180/18181: 18080 на учебном
компьютере занят. Среда p14 остаётся работать независимо; текущий playbook
описывает p15.

```powershell
docker build -t ri-predict:p15 .
docker build -t ri-notify:p15 ../ml-notification-service
docker build -t ansible-lab:7 deploy/ansible

docker run --rm -v "${PWD}:/work" -v /var/run/docker.sock:/var/run/docker.sock -w /work/deploy/ansible ansible-lab:7 ansible-playbook -i inventory.ini site.yml --syntax-check
docker run --rm -v "${PWD}:/work" -v /var/run/docker.sock:/var/run/docker.sock -w /work/deploy/ansible ansible-lab:7 ansible-playbook -i inventory.ini site.yml
# повторный запуск: PLAY RECAP ... changed=0 failed=0

docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' ri-notify-p15
curl http://localhost:28080/ready
curl http://localhost:28081/ready
```

В Git Bash перед этими командами нужен `export MSYS_NO_PATHCONV=1`, иначе
пути `/work` и `/var/run/docker.sock` будут переписаны в пути Windows.

**Идемпотентность.** Модули community.docker сравнивают описанное состояние с
фактическим, в задачах нет `recreate`/`restart`, `appends: true` у сети не
отключает подключённые контейнеры. Шаблон перезаписывается только при
изменении содержимого.

**Изменение конфигурации.** Смена `log_level: INFO` → `DEBUG` меняет
`generated/notify.env`; модуль читает `env_file`, видит новое значение
`LOG_LEVEL` и пересоздаёт только контейнер уведомлений (`changed=2`: шаблон и
контейнер). Том остаётся, поэтому файлы сообщений и `processed_ids.json`
сохраняются, а повтор с прежним `message_id` возвращает `duplicate`. При DEBUG
сервис уведомлений пишет при запуске событие `settings_loaded` с фактическими
путями — так видно, что файл настроек дошёл до процесса. Запуск с
`--diff` показывает изменение и в файле, и в переменных контейнера.

Корректность playbook (роли, переменные, шаблон, порты, путь тома, отсутствие
принудительного пересоздания) проверяет `tests/test_deploy_ansible.py`,
синтаксис — задание CI.

Удаление учебных сред:

```bash
docker rm -f ri-predict-p15 ri-notify-p15 ri-predict-p14 ri-notify-p14
docker network rm ri-p15 ri-p14
docker volume rm ri-notify-data-p15 ri-notify-data-p14   # удаляет сохранённые уведомления
```

## Kubernetes

Каталог [`k8s/`](k8s) переносит оба сервиса в локальный кластер Kubernetes
(kind, кластер `ri-lab`). Код сервиса уведомлений остаётся в своём
репозитории, здесь только манифесты.

```text
Windows ─ kubectl port-forward 18280 ─▶ Service ri-predict:8000 ─▶ Pod ri-predict (ri-predict:p16)
                                                │ NOTIFICATION_URL=http://ri-notify:8001
Windows ─ kubectl port-forward 18281 ─▶ Service ri-notify:8001  ─▶ Pod ri-notify  (ri-notify:p16)
                               namespace ri-p16, Service типа ClusterIP
```

| Файл | Объект |
| --- | --- |
| `k8s/namespace.yaml` | Namespace `ri-p16` |
| `k8s/configmap.yaml` | ConfigMap `ri-predict-config`: `NOTIFICATION_URL=http://ri-notify:8001`, `LOG_LEVEL=INFO` |
| `k8s/pvc.yaml` | PVC `ri-notify-data`: 1Gi, ReadWriteOnce (StorageClass по умолчанию) |
| `k8s/predict-deployment.yaml` | Deployment `ri-predict`: 1 реплика, `ri-predict:p16`, порт 8000, `envFrom` ConfigMap, probes |
| `k8s/predict-service.yaml` | Service `ri-predict` (ClusterIP, 8000), selector `app: ri-predict` |
| `k8s/notify-deployment.yaml` | Deployment `ri-notify`: 1 реплика, `Recreate`, `ri-notify:p16`, порт 8001, PVC на `/app/var`, probes |
| `k8s/notify-service.yaml` | Service `ri-notify` (ClusterIP, 8001), selector `app: ri-notify` |
| `k8s/kustomization.yaml` | список ресурсов и namespace для `kubectl apply -k` |

Образы локальные: тег `p16` (не `latest`) и `imagePullPolicy: IfNotPresent`,
поэтому kubelet берёт их из узла kind, куда они загружены `kind load`.

```bat
kind create cluster --name ri-lab
docker build -t ri-predict:p16 .
docker build -t ri-notify:p16 ..\ml-notification-service
kind load docker-image ri-predict:p16 ri-notify:p16 --name ri-lab

kubectl kustomize k8s
kubectl apply -k k8s
kubectl rollout status deployment/ri-predict -n ri-p16
kubectl rollout status deployment/ri-notify -n ri-p16
kubectl get deployments,pods,services -n ri-p16

REM два отдельных окна: 18080 на учебном компьютере занят, поэтому 18280/18281
kubectl port-forward -n ri-p16 service/ri-predict 18280:8000
kubectl port-forward -n ri-p16 service/ri-notify 18281:8001
curl http://localhost:18280/ready
kubectl exec -n ri-p16 deployment/ri-notify -- ls -1 /app/var/messages
```

Внутри кластера имя `ri-notify` разрешает DNS Kubernetes (Service в том же
namespace), с Windows адреса ClusterIP недоступны — для проверки нужен
`port-forward`. С практики 17 каталог `/app/var` сервиса уведомлений (и `messages/`, и
`processed_ids.json`) — это PVC `ri-notify-data`, поэтому данные переживают
замену Pod.

| Проверка | Путь | Что означает отказ |
| --- | --- | --- |
| `readinessProbe` | `GET /ready` (период 5 с) | Pod исключается из Service, трафик не идёт; процесс не перезапускается |
| `livenessProbe` | `GET /health` (задержка 5–10 с, период 10 с) | процесс завис — kubelet перезапускает контейнер |

`/ready` предсказаний проверяет и соседа, поэтому, пока Pod уведомлений
пересоздаётся, Pod предсказаний временно не готов, но не перезапускается.
У уведомлений стратегия `Recreate` и одна реплика: файловый реестр не
согласуется между репликами, а том RWO не должен использоваться двумя Pod сразу.

```bat
kubectl apply -k k8s
kubectl get pvc,pods,deployments -n ri-p16
kubectl exec -n ri-p16 deployment/ri-predict -- printenv NOTIFICATION_URL
kubectl rollout restart deployment/ri-notify -n ri-p16
kubectl rollout status deployment/ri-notify -n ri-p16
kubectl get pods -n ri-p16 -l app=ri-notify
REM повтор с прежним message_id → duplicate, файл один
```

 Согласованность меток, портов, образов и адреса
проверяет `tests/test_k8s_manifests.py`.

## Тестирование

```bash
pytest
```

Ожидаемый результат:

```text
89 passed
```

Проверки разделены по уровням — так понятно, на каком слое возникла ошибка:

| Уровень | Файл | Что проверяет |
| --- | --- | --- |
| Модульный (профиль) | `tests/test_feature_profile.py` | построение профиля, включительные границы, список всех нарушений, неизменяемость кеша |
| Модульный (модель) | `tests/test_model_service.py` | `predict_one()` без HTTP: структура результата, узнаваемые объекты, отказ при неверном числе признаков, загрузка артефакта один раз |
| Модульный (CLI) | `tests/test_predict.py` | чтение CSV, форматы вывода `text`/`json`, ошибки CLI-сценария из практик 1–2 |
| API | `tests/test_api.py` | `GET /health` и успешный `POST /predict` через `TestClient` |
| Негативный | `tests/test_api.py` | некорректный JSON (нет поля, неверный тип, значение ≤ 0, пустое тело) → **422**; сервис остаётся живым |
| Интеграционный | `tests/test_model_service.py`, `tests/test_api.py` | сервис предсказывает тем же артефактом, что сохранён на диске; при отсутствии артефакта `/health` возвращает `model_ready=false`, а `/predict` — **503** |
| Профиль и страница | `tests/test_api.py` | `GET /features` отдаёт профиль всех признаков; объект на границе принимается; значение вне диапазона → 422 с именем признака, значением и границами; отклонённый запрос не доходит до модели; `GET /` отдаёт HTML |
| Интеграция с уведомлениями | `tests/test_notification_client.py` | контракт `POST /notifications`, явный timeout; отказ соединения (в т.ч. реальный закрытый порт), timeout, 409 и 5xx → коды причин; `/predict` отвечает 502 с `error_type=integration`; при 422 и 503 сервис уведомлений не вызывается |
| Наблюдаемость | `tests/test_observability.py` | `X-Request-ID` возвращается и передаётся сервису уведомлений; повтор с тем же ID → `duplicate` и WARNING; JSON-поля журнала; ERROR с `error_type`; `/metrics` в формате Prometheus, рост счётчиков, отсутствие уникальных значений в метках |
| Health и readiness | `tests/test_readiness.py` | `/health` 200 при любом состоянии соседа; `/ready` 200/503 с кодом причины и без внутренних подробностей; явный timeout проверки; readiness не отправляет сообщений; отказ хранилища → 502, ERROR в журнале с тем же `request_id`, рост 5xx; повтор не исправляет отказ |
| Контракт | `tests/test_api.py` | `/openapi.json` содержит маршруты и поля `PredictRequest`; `/docs` открывается |

`TestClient` поднимает приложение внутри процесса pytest, поэтому отдельный
`uvicorn` и браузер для тестов не нужны.

Тестовая конфигурация:

- `pytest.ini` — `pythonpath = . src`, чтобы тесты импортировали `app`, `src` и
  модули первой практики без установки проекта;
- `tests/conftest.py` — фикстуры: `trained_model_path` обучает модель один раз
  за сессию во временный каталог, `client` подменяет артефакт в сервисе и
  отдаёт `TestClient`, `client_without_model` моделирует отсутствие модели,
  `notification_service` (autouse) подменяет сервис уведомлений фейком на
  `httpx.MockTransport`: настоящий HTTP-клиент выполняет запрос целиком, но
  без сети и второго процесса; режимы `down`/`timeout`/`error` моделируют отказы.

Тесты не зависят от наличия `models/model.pkl` в репозитории и не изменяют его.

Запуск отдельных уровней:

```bash
pytest tests/test_api.py -v
pytest tests/test_model_service.py -v
```

## Запуск в Docker

Требуется Docker (проверено на Docker Desktop 28.5.1). Образ описан в
[`Dockerfile`](Dockerfile), контекст сборки ограничен файлом
[`.dockerignore`](.dockerignore).

**Перед сборкой обучите модель:** артефакт `models/model.pkl` не хранится в Git,
а внутрь образа копируется готовым — обучение при сборке и в обработчике
запроса не выполняется.

```bash
python src/train.py
docker build -t ml-api:practice5 .
docker image ls ml-api
```

Запуск контейнера: порт 8000 контейнера публикуется как порт 8080 хоста, путь к
модели передаётся переменной окружения:

```bash
docker run -d --name ml-api-p5 -p 8080:8000 -e MODEL_PATH=/app/models/model.pkl ml-api:practice5
docker ps
```

Если порт 8080 на хосте уже занят другим приложением, подставьте любой
свободный порт — меняется только левая часть: `-p 8088:8000`.

Проверка API с хоста:

```bash
curl http://localhost:8080/health
# {"status":"ok","model_ready":true}

curl -X POST http://localhost:8080/predict   -H "Content-Type: application/json"   --data-raw '{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2}'
# {"class_id":0,"class_name":"setosa"}
```

Диагностика и остановка:

```bash
docker logs ml-api-p5           # журнал uvicorn и запросы
docker exec ml-api-p5 pwd       # /app — каталог из WORKDIR
docker exec ml-api-p5 ls -la /app
docker stats --no-stream ml-api-p5
docker stop ml-api-p5
docker rm ml-api-p5
```

Контейнер можно удалить и создать заново из того же образа — результат не
меняется, потому что состояние целиком описано образом и параметрами запуска.

Что важно в этом Dockerfile:

| Инструкция | Назначение |
| --- | --- |
| `FROM python:3.12-slim` | базовый образ с явным тегом версии |
| `WORKDIR /app` | рабочий каталог **внутри** образа; каталог на хосте не меняется |
| `COPY requirements.txt` → `RUN pip install` | зависимости ставятся до копирования кода, поэтому при правке кода слой с зависимостями берётся из кеша |
| `COPY app src models` | код приложения и готовый артефакт модели |
| `EXPOSE 8000` | документирует порт приложения, но **не** открывает порт на хосте — это делает `-p` |
| `CMD … --host 0.0.0.0` | внутри контейнера сервис должен слушать все интерфейсы: `127.0.0.1` был бы доступен только изнутри контейнера |

## Интеграционный стенд (Docker Compose)

Стенд поднимает два сервиса: `api` — тот же образ, что в практике 5, и `client` —
отдельный компонент, который делает один запрос `POST /predict` и сохраняет ответ
в `results/prediction.json`.

С практики 11 в стенд добавлен третий сервис — `notify`, сервис уведомлений из
отдельного репозитория (собирается из `../ml-notification-service`). `api`
стартует после того, как `notify` стал healthy, и обращается к нему по
`http://notify:8001`; состояние уведомлений хранится в томе `notify_data`.

```text
Командная строка хоста
        │  http://localhost:8080/health
        ▼
┌────────────────┐      сеть app_net      ┌────────────────┐
│ api            │ ◄───────────────────── │ client         │
│ :8000          │  http://api:8000       │ POST /predict  │
└────────────────┘                        └───────┬────────┘
                                                  │ /results
                                                  ▼
                                        ./results на хосте
```

`api` — это DNS-имя сервиса внутри сети Compose. `localhost` внутри контейнера
`client` означает сам `client`, поэтому обращение к API идёт по `http://api:8000`.
Пользователь с хоста ходит на `http://localhost:8080`, потому что этот порт
опубликован параметром `ports`.

Запуск (модель должна быть обучена, см. раздел «Запуск в Docker»):

```bash
docker compose config         # проверка конфигурации
docker compose up --build -d
docker compose ps -a
```

`api` поднимается первым; `client` стартует только после того, как healthcheck
`api` перешёл в состояние `healthy` (`depends_on: condition: service_healthy`).
Клиент одноразовый: после успешного запроса он завершается со статусом
`Exited (0)` — это нормальное состояние, а не ошибка.

Проверка результата:

```bash
docker compose logs api
docker compose logs client
curl http://localhost:8080/health
cat results/prediction.json          # PowerShell: Get-Content .\results\prediction.json
esults\prediction.json
```

```json
{
  "class_id": 0,
  "class_name": "setosa"
}
```

Если порт 8080 на хосте занят, задайте другой через переменную `API_HOST_PORT`
(в `compose.yaml` она подставляется в левую часть `ports`):

```bash
API_HOST_PORT=8088 docker compose up --build -d
```

### Диагностический опыт: почему не `localhost`

```bash
docker compose run --rm -e API_URL=http://localhost:8000 client
```

```text
error: запрос к API не выполнен: ... Failed to establish a new connection:
[Errno 111] Connection refused
```

Внутри контейнера `client` адрес `localhost` указывает на сам контейнер клиента,
где на порту 8000 никто не слушает. Опубликованный порт хоста здесь тоже не
помогает: контейнеры общаются напрямую по сети Compose. Правильный адрес —
`http://api:8000`, он задан в `compose.yaml`:

```bash
docker compose run --rm client     # HTTP 200, ответ сохранён
```

### Остановка

```bash
docker compose down
cat results/prediction.json
```

`down` удаляет контейнеры и сеть проекта, но `results/prediction.json` остаётся
на хосте: каталог подключён как bind mount `./results:/results`, где левая часть —
путь на хосте, правая — путь внутри контейнера.

Сам файл результата в Git не хранится (он в `.gitignore`), каталог остаётся в
репозитории за счёт `results/.gitkeep`.

## CI/CD

Конвейер описан в [`.github/workflows/ci.yaml`](.github/workflows/ci.yaml) и
хранится в репозитории вместе с кодом: он меняется через те же ветки и pull
request, поэтому его история видна наравне с историей приложения.

**События запуска**

| Событие | Когда срабатывает | Зачем |
| --- | --- | --- |
| `push` в `main` | изменения в `app/`, `src/`, `client/`, `tests/`, `Dockerfile`, `requirements.txt`, `pytest.ini`, сам workflow | основная ветка всегда проверена |
| `pull_request` | любой PR | ошибки видны до слияния |
| `workflow_dispatch` | ручной запуск из интерфейса | перепроверка без новых коммитов |

**Jobs**

1. `check` — установка зависимостей, проверка синтаксиса `python -m compileall`
   и запуск `pytest -q`. Тесты идут без ручного старта uvicorn и без браузера.
2. `build-image` — связана с `check` через `needs`, поэтому стартует только
   после успешных проверок. Обучает артефакт модели (`python src/train.py`),
   собирает образ по `Dockerfile` и прогоняет smoke-тест: запускает контейнер и
   проверяет `/health` и `/predict`. Образ никуда не публикуется (`push: false`).

Сборка выполняется на runner-е средствами buildx: образ собирается в
изолированной среде CI, а не на компьютере студента, и не зависит от локально
установленного Docker.

Артефакт `models/model.pkl` не хранится в Git, поэтому в CI он создаётся до
сборки образа. Внутри `Dockerfile` обучения нет — образ только копирует готовый
файл.

**Локальная проверка перед push** (те же команды, что и в CI):

```bash
pytest -q
python -m compileall -q app src client
docker build -t ml-api:local .
```

Ссылка на запуски: [вкладка Actions репозитория](https://github.com/AloxaGG/ml-integration-lab/actions).

### Доставка (dry run)

Отдельный workflow
[`.github/workflows/delivery.yaml`](.github/workflows/delivery.yaml) показывает
CD-сценарий: какая версия доставляется, какие проверки должны пройти до
обновления сервиса, какими командами сервис обновляется, как выполняется smoke
test и как откатиться на предыдущую версию.

**Тестового сервера в учебной работе нет**, поэтому реальная доставка не
выполняется: jobs печатают в лог команды, которые выполнили бы обновление.
Адреса `registry.example.local` и `test.example.local` — заглушки.

Запуск только ручной: вкладка **Actions** → **Test Delivery Dry Run** → **Run
workflow**. Доставку в тестовую среду выкатывают осознанно, а не на каждый push.

| Job | Зависимости | Что делает |
| --- | --- | --- |
| `build` | — | формирует тег версии `test-<первые 12 символов SHA>` и публикует его как output `image-tag` через `$GITHUB_OUTPUT` |
| `smoke_api_tests_stub` | `build` | печатает команды `curl` для `/health` и `/predict` проверяемого образа |
| `docs_checks` | `build` | проверяет, что README на месте и содержит описание доставки |
| `deploy_dry_run` | `build`, `smoke_api_tests_stub`, `docs_checks` | печатает команды `docker pull` / `stop` / `rm` / `run`, smoke test и команды отката |

Проверки `smoke_api_tests_stub` и `docs_checks` зависят только от `build`,
поэтому идут параллельно. `deploy_dry_run` ждёт их все через `needs` и
запускается при условии `success() && github.ref == 'refs/heads/main'`: доставка
не должна начинаться, если хоть одна проверка упала или запуск сделан не из
основной ветки. Тег берётся из `needs.build.outputs.image-tag` — он задаётся в
одном месте и не может разойтись между jobs.

Команды, которые печатает `deploy_dry_run`:

```bash
docker pull registry.example.local/ml-api:test-<sha>
docker stop ml-api-test || true
docker rm ml-api-test || true
docker run -d --name ml-api-test -p 8080:8000   -e MODEL_PATH=/app/models/model.pkl registry.example.local/ml-api:test-<sha>
curl -f http://test.example.local:8080/health
```

**Откат** выполняется теми же командами, но с предыдущим проверенным тегом
(`PREVIOUS_TAG=previous-stable`). В рабочем проекте такой тег хранится в
registry (например, метка `stable`, которая переставляется только после
успешного smoke test), чтобы всегда была версия, к которой можно вернуться.

**Как заменить dry run на реальную доставку.** Когда появится тестовый сервер,
`deploy_dry_run` заменяется на `deploy_test`, а команды `echo` — на `ssh` или
вызовы API сервера. Значения `DEPLOY_HOST`, `DEPLOY_USER`, `SSH_KEY`,
`REGISTRY_TOKEN` должны храниться в секретах CI, а не в репозитории. В этой
работе секреты не нужны и не добавляются.

## Документация API (опубликованная)

Swagger UI опубликован автоматически:
**https://aloxagg.github.io/ml-integration-lab/api/**
(стартовая страница — https://aloxagg.github.io/ml-integration-lab/,
схема — https://aloxagg.github.io/ml-integration-lab/api/openapi.json).

Как это работает:

1. workflow [`.github/workflows/publish-api-docs.yaml`](.github/workflows/publish-api-docs.yaml)
   запускается при push в `main` (и вручную через **Run workflow**);
2. job `build` импортирует приложение и вызывает `app.openapi()` через
   [`scripts/export_openapi.py`](scripts/export_openapi.py), сохраняя схему в
   `site/api/openapi.json`, проверяет, что JSON валиден и файлы Swagger UI на
   месте, и отдаёт каталог `site/` как артефакт Pages;
3. job `deploy` публикует этот артефакт.

Схема **не хранится в репозитории**: она собирается в CI из кода того коммита,
который запустил публикацию, поэтому опубликованная документация не может
разойтись с кодом. Веб-сервер при этом не запускается — `app.openapi()`
возвращает схему прямо из объекта приложения.

Файлы Swagger UI (`swagger-ui.css`, `swagger-ui-bundle.js`) лежат в
`docs/api/` — CDN не используется, сайт работает на файлах репозитория. Все
пути в `docs/api/index.html` относительные (`./openapi.json`), потому что сайт
публикуется в подкаталоге `/<имя-репозитория>/`.

| Путь в репозитории | Назначение |
| --- | --- |
| `docs/index.html` | стартовая страница со ссылкой на `./api/` |
| `docs/api/index.html` | страница Swagger UI, `url: './openapi.json'` |
| `docs/api/swagger-ui.css`, `docs/api/swagger-ui-bundle.js` | локальные файлы Swagger UI |
| `scripts/export_openapi.py` | импортирует `app` и сохраняет `app.openapi()` |
| `.github/workflows/publish-api-docs.yaml` | собирает `site/` и публикует его |

Локальная проверка экспорта схемы:

```bash
python scripts/export_openapi.py --output site/api/openapi.json
```

## Конфигурация и зависимости

Параметры проекта собраны в [`src/config.py`](src/config.py):

| Параметр | Значение | Назначение |
| --- | --- | --- |
| `PROJECT_ROOT` | каталог репозитория | база для всех путей |
| `MODEL_PATH` | `models/model.pkl` | артефакт модели (переопределяется переменной окружения `MODEL_PATH`) |
| `SAMPLE_PATH` | `data_sample/sample.csv` | входные данные по умолчанию |
| `DEFAULT_NOTIFICATION_URL` | `http://127.0.0.1:8021` | адрес сервиса уведомлений (переопределяется `NOTIFICATION_URL`) |
| `DEFAULT_NOTIFICATION_TIMEOUT` | `2.0` | timeout вызова сервиса уведомлений, с (`NOTIFICATION_TIMEOUT`) |
| `DEFAULT_NOTIFICATION_READY_TIMEOUT` | `1.0` | timeout проверки `GET /ready` сервиса уведомлений, с (`NOTIFICATION_READY_TIMEOUT`) |
| `FEATURE_COLUMNS` | 4 столбца Iris | интерфейс входных данных |
| `OUTPUT_FORMATS` | `("text", "json")` | допустимые форматы вывода `predict.py` |
| `DEFAULT_OUTPUT_FORMAT` | `"text"` | формат вывода по умолчанию |
| `TEST_SIZE` | `0.25` | доля отложенной выборки |
| `RANDOM_STATE` | `42` | воспроизводимость разбиения и обучения |
| `MAX_ITER` | `300` | предел итераций логистической регрессии |

Пути к модели и входному файлу, а также формат вывода можно переопределить
аргументами командной строки, не меняя код.

Зависимости зафиксированы по версиям в `requirements.txt`:
`scikit-learn`, `joblib`, `pandas` — модель; `fastapi`, `uvicorn`, `pydantic` —
API-сервис; `prometheus-client` — метрики; `pytest`, `httpx` — тесты и HTTP-клиент уведомлений. Точные версии указаны в
`requirements.txt`.
Проект проверен на Python 3.13.

## Публикация репозитория

Если проект собирается с нуля, первая отправка в удалённый репозиторий выглядит так:

```bash
git branch -M main
git remote add origin https://github.com/<username>/<repository>.git
git push -u origin main
```

## Внесение изменений

Изменения попадают в `main` не прямой правкой, а через отдельную ветку и
merge request (pull request):

```bash
git switch main
git pull
git switch -c feature/<краткое-имя>
# изменить код, тесты и README; перед каждым коммитом — git status и git diff
pytest
git push -u origin feature/<краткое-имя>
```

В описании merge request указываются цель изменения, способ проверки и риски.
Перед слиянием `main` подтягивается в ветку (`git merge origin/main`),
конфликты разрешаются вручную, после чего тесты запускаются повторно.

## Ограничения

- Проект учебный: цель работы — инженерная организация репозитория, а не
  качество модели.
- Датасет Iris маленький и встроен в scikit-learn; предобработка отсутствует.
- Модель (логистическая регрессия с параметрами по умолчанию) не подбиралась и
  не валидировалась кросс-валидацией; accuracy приведена справочно.
- `predict.py` обрабатывает один объект — первую строку CSV; пакетное
  предсказание не реализовано (для одного объекта есть API и страница).
- Профиль признаков построен по исходному набору Iris: он описывает границы
  обучающих данных, а не физически возможные значения.
- Артефакт модели не версионируется и не хранится в Git: после клонирования
  репозитория нужно выполнить `python src/train.py`.
