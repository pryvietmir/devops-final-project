# Task Tracker — DevOps-процесс для REST-сервиса

[![CI](https://github.com/pryvietmir/devops-final-project/actions/workflows/ci.yml/badge.svg)](https://github.com/pryvietmir/devops-final-project/actions/workflows/ci.yml)

Итоговый проект по дисциплине «DevOps». Сервис **Task Tracker** — простой REST API для управления
списком задач (CRUD). Бизнес-логика минимальна: основной упор сделан на DevOps-процесс — Git, CI,
статический анализ, Docker, версионирование образов, мониторинг и нагрузочное тестирование.

Отчёт с доказательствами выполнения требований: **[REPORT.md](REPORT.md)**.

## Содержание

- [Архитектура](#архитектура)
- [Стек и инструменты](#стек-и-инструменты)
- [Структура репозитория](#структура-репозитория)
- [API](#api)
- [Быстрый старт (Docker Compose)](#быстрый-старт-docker-compose)
- [Конфигурация](#конфигурация)
- [Локальная разработка без Docker](#локальная-разработка-без-docker)
- [CI/CD](#cicd)
- [Версионирование и Docker-образы](#версионирование-и-docker-образы)
- [Мониторинг](#мониторинг)
- [Нагрузочное тестирование](#нагрузочное-тестирование)
- [Kubernetes (расширение)](#kubernetes-расширение)
- [Демонстрация полного цикла](#демонстрация-полного-цикла)
- [Известные проблемы и решения](#известные-проблемы-и-решения)

## Архитектура

```mermaid
flowchart LR
    dev[Разработчик] -- git push / PR --> gh[GitHub]
    gh --> ci[GitHub Actions<br/>Ruff · pytest · pip-audit<br/>docker build · smoke test]
    ci -- docker push --> ghcr[(GHCR<br/>ghcr.io/pryvietmir/devops-final-project)]
    ghcr -- docker pull --> compose

    subgraph compose[Docker Compose]
        app[task-tracker<br/>Flask + Gunicorn<br/>:8000]
        prom[Prometheus<br/>:9090]
        graf[Grafana<br/>:3000]
        prom -- scrape /metrics каждые 5 с --> app
        graf -- PromQL --> prom
    end

    user[Клиент / curl / JMeter] -- HTTP --> app
```

## Стек и инструменты

| Задача | Инструмент |
|---|---|
| Язык / фреймворк | Python 3.12, Flask 3, Gunicorn |
| Тесты | pytest, pytest-cov |
| Статический анализ | Ruff (lint + format) |
| Проверка зависимостей | pip-audit |
| CI/CD | GitHub Actions |
| Контейнеризация | Docker (multi-stage), Docker Compose |
| Реестр образов | GitHub Container Registry (GHCR) |
| Метрики | prometheus-client, Prometheus |
| Дашборды | Grafana (provisioning из файлов) |
| Нагрузочное тестирование | Apache JMeter 5.6.3 |
| Оркестрация (расширение) | Kubernetes (kind) |

## Структура репозитория

```
app/                       исходный код сервиса
  main.py                  Flask-приложение и REST-эндпоинты
  storage.py               потокобезопасное in-memory хранилище
  metrics.py               инструментализация Prometheus и /metrics
tests/                     автотесты pytest
scripts/smoke_test.sh      проверка основных сценариев API через curl
Dockerfile                 multi-stage образ, non-root пользователь, HEALTHCHECK
docker-compose.yml         app + Prometheus + Grafana
.env.example               пример переменных окружения (без секретов)
monitoring/
  prometheus/prometheus.yml   конфигурация сбора метрик
  prometheus/alerts.yml       правила оповещений
  grafana/provisioning/       datasource и провайдер дашбордов
  grafana/dashboards/         JSON дашборда
loadtest/
  load_test.jmx            сценарий JMeter
  run_load_test.sh         запуск нагрузочного теста
  results/                 HTML-отчёт JMeter и сводка
k8s/                       манифесты Kubernetes (расширение)
.github/workflows/         CI и Release пайплайны
docs/screenshots/          подтверждения (скриншоты)
REPORT.md                  отчёт с доказательствами
```

## API

| Метод | Путь | Описание | Ответ |
|---|---|---|---|
| GET | `/` | Информация о сервисе | 200 |
| GET | `/health` | Проверка работоспособности | 200 |
| GET | `/api/tasks` | Список задач (фильтр `?done=true\|false`) | 200 |
| POST | `/api/tasks` | Создать задачу `{"title", "description?", "done?"}` | 201 / 400 |
| GET | `/api/tasks/<id>` | Получить задачу | 200 / 404 |
| PUT | `/api/tasks/<id>` | Изменить задачу (частично) | 200 / 400 / 404 |
| DELETE | `/api/tasks/<id>` | Удалить задачу | 204 / 404 |
| GET | `/metrics` | Метрики в формате Prometheus | 200 |

Данные хранятся в памяти процесса: при перезапуске контейнера список задач очищается. Для учебного
проекта это осознанное упрощение (база данных не обязательна по заданию).

### Примеры запросов

```bash
$ curl -s http://localhost:8000/health
{"status":"ok","uptime_seconds":12.34,"version":"1.0.0"}

$ curl -s -X POST http://localhost:8000/api/tasks \
    -H 'Content-Type: application/json' \
    -d '{"title":"Настроить CI","description":"GitHub Actions"}'
{"created_at":"2026-12-16T12:00:00+00:00","description":"GitHub Actions","done":false,"id":1,"title":"Настроить CI","updated_at":"2026-12-16T12:00:00+00:00"}

$ curl -s http://localhost:8000/api/tasks
[{"created_at":"...","description":"GitHub Actions","done":false,"id":1,"title":"Настроить CI","updated_at":"..."}]

$ curl -s -X PUT http://localhost:8000/api/tasks/1 \
    -H 'Content-Type: application/json' -d '{"done":true}'
{"created_at":"...","description":"GitHub Actions","done":true,"id":1,"title":"Настроить CI","updated_at":"..."}

$ curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://localhost:8000/api/tasks/1
204

$ curl -s http://localhost:8000/api/tasks/1
{"error":"Not Found","message":"Task 1 not found"}

$ curl -s http://localhost:8000/metrics | grep http_requests_total
http_requests_total{endpoint="/health",method="GET",status="200"} 1.0
```

## Быстрый старт (Docker Compose)

Требования: Docker 24+ и Docker Compose v2 (`docker compose`; также работает `docker-compose`).

```bash
git clone https://github.com/pryvietmir/devops-final-project.git
cd devops-final-project
cp .env.example .env            # необязательно: без .env используются значения по умолчанию
docker compose up -d            # собирает образ приложения и поднимает app + Prometheus + Grafana
docker compose ps               # task-tracker должен быть в состоянии (healthy)
./scripts/smoke_test.sh         # проверка основных сценариев API
```

Запуск уже опубликованного образа из GHCR вместо локальной сборки:

```bash
APP_IMAGE=ghcr.io/pryvietmir/devops-final-project APP_VERSION=1.0.0 docker compose up -d --no-build
```

| Сервис | URL | Учётные данные |
|---|---|---|
| REST API | http://localhost:8000 | — |
| Prometheus | http://localhost:9090 | — |
| Grafana | http://localhost:3000 | `admin` / значение `GRAFANA_ADMIN_PASSWORD` (по умолчанию `admin`) |

Остановка: `docker compose down` (с удалением данных Prometheus/Grafana — `docker compose down -v`).
Повторный запуск выполняется той же командой `docker compose up -d`.

## Конфигурация

Вся изменяемая конфигурация передаётся через переменные окружения (файл `.env` в `.gitignore`,
пример — [.env.example](.env.example)).

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `APP_VERSION` | `1.0.0` | Версия (тег образа, отдаётся в `/health`) |
| `APP_IMAGE` | `task-tracker` | Имя образа (для GHCR: `ghcr.io/pryvietmir/devops-final-project`) |
| `APP_ENV` | `dev` | Окружение |
| `APP_PORT` | `8000` | Порт приложения |
| `LOG_LEVEL` | `INFO` | Уровень логирования |
| `GUNICORN_THREADS` | `8` | Количество потоков Gunicorn |
| `PROMETHEUS_PORT` | `9090` | Внешний порт Prometheus |
| `GRAFANA_PORT` | `3000` | Внешний порт Grafana |
| `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` | `admin` / `admin` | Учётные данные Grafana |

Секреты в репозитории не хранятся: пароли задаются в локальном `.env`, а в CI используется только
автоматический `secrets.GITHUB_TOKEN`.

## Локальная разработка без Docker

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && ruff format --check .   # статический анализ
pytest --cov=app                        # тесты
pip-audit -r requirements.txt           # уязвимости зависимостей
python -m app.main                      # http://localhost:8000
```

## CI/CD

Пайплайн [`.github/workflows/ci.yml`](.github/workflows/ci.yml) запускается при `push` в `main`,
при создании/обновлении Pull Request в `main`, при пуше тега `v*.*.*` и вручную.

```mermaid
flowchart LR
    push[push / PR / tag] --> lint[Ruff lint + format]
    push --> test[pytest + coverage]
    push --> audit[pip-audit]
    lint --> docker
    test --> docker[docker build → smoke test → docker save]
    docker --> artifact[(артефакт:<br/>образ .tar.gz,<br/>отчёты тестов)]
    docker -- не PR --> ghcr[(push в GHCR)]
```

| Job | Что делает | Артефакты |
|---|---|---|
| `lint` | `ruff check --output-format=github` (аннотации в PR) и `ruff format --check` | `ruff-report.json` |
| `test` | `pip check`, `pytest` с покрытием | `junit.xml`, `coverage.xml` |
| `security` | `pip-audit` по `requirements.txt` | отчёт в Summary |
| `docker` | сборка образа, smoke-тест контейнера, `docker save`, публикация в GHCR | `docker-image-<version>` |

Любая ошибка линтера, теста или сборки делает workflow красным, а job `docker` не запускается
(`needs: [lint, test]`). Пример намеренно сломанного теста — в [REPORT.md](REPORT.md#5-ci).

[`.github/workflows/release.yml`](.github/workflows/release.yml) при пуше тега создаёт GitHub Release.

## Версионирование и Docker-образы

Используется [SemVer](https://semver.org/). Источник версии — `pyproject.toml` / `app/__init__.py`,
релиз фиксируется git-тегом `vX.Y.Z`.

| Событие | Теги образа в GHCR |
|---|---|
| push в `main` | `latest`, `sha-<short_sha>` |
| тег `v1.2.3` | `1.2.3`, `1.2`, `sha-<short_sha>` |
| Pull Request | образ собирается и проверяется, но не публикуется |

Связь образа с исходным кодом: тег `sha-<short_sha>`, OCI-метки `org.opencontainers.image.revision`
и `org.opencontainers.image.version`, а также поле `version` в ответе `/health`.

```bash
docker pull ghcr.io/pryvietmir/devops-final-project:1.0.0
docker inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' \
  ghcr.io/pryvietmir/devops-final-project:1.0.0
docker run --rm -p 8000:8000 ghcr.io/pryvietmir/devops-final-project:1.0.0
```

Выпуск новой версии:

```bash
# 1. поднять версию в pyproject.toml и app/__init__.py, закоммитить
git tag -a v1.1.0 -m "Release v1.1.0"
git push origin v1.1.0          # CI соберёт и опубликует ghcr.io/pryvietmir/devops-final-project:1.1.0
```

Локальное сохранение и загрузка образа без реестра (также доступно как артефакт CI):

```bash
docker save task-tracker:1.0.0 | gzip > task-tracker-1.0.0.tar.gz
docker load < task-tracker-1.0.0.tar.gz
```

## Мониторинг

- Приложение отдаёт метрики на `/metrics` (библиотека `prometheus-client`):
  - `http_requests_total{method,endpoint,status}` — счётчик запросов;
  - `http_request_duration_seconds{method,endpoint}` — гистограмма времени ответа;
  - `http_requests_in_progress` — запросы в обработке;
  - `tasks_total` — количество задач;
  - `app_info{version,env}` — версия приложения.
- Prometheus ([prometheus.yml](monitoring/prometheus/prometheus.yml)) опрашивает сервис каждые 5 секунд;
  доступность определяется встроенной метрикой `up`.
- Правила оповещений ([alerts.yml](monitoring/prometheus/alerts.yml)): сервис недоступен,
  доля 5xx > 5 %, p95 > 500 мс.
- Grafana поднимается с уже подключённым datasource и дашбордом
  [task-tracker.json](monitoring/grafana/dashboards/task-tracker.json) (provisioning).

Панели дашборда «Task Tracker — REST service»: доступность (текущая и за период), RPS, общее число
запросов, доля 5xx, p95; RPS по эндпоинтам; p50/p95/p99; ошибки 4xx/5xx по статусам; среднее время
ответа по эндпоинтам; доступность во времени; запросы в обработке; количество задач.

Проверка мониторинга:

```bash
curl -s localhost:9090/api/v1/targets | grep -o '"health":"[a-z]*"'      # "health":"up"
curl -s 'localhost:9090/api/v1/query?query=up{job="task-tracker"}'        # value = 1
./scripts/smoke_test.sh                                                   # сгенерировать трафик
# открыть http://localhost:3000 → Dashboards → DevOps → Task Tracker — REST service
```

Проверка алерта `TaskTrackerDown`: `docker compose stop app`, через ~30 секунд алерт переходит в
состояние *Firing* на http://localhost:9090/alerts, панель доступности становится красной;
`docker compose start app` — восстановление.

![Grafana](docs/screenshots/grafana-dashboard.png)

## Нагрузочное тестирование

Сценарий [loadtest/load_test.jmx](loadtest/load_test.jmx): каждый виртуальный пользователь в цикле
выполняет `GET /health → POST /api/tasks → GET /api/tasks/{id} → PUT /api/tasks/{id} →
GET /api/tasks?done=true → DELETE /api/tasks/{id} → GET /api/tasks/{missing}` (ожидается 404).
Каждый запрос проверяется Response Assertion по коду ответа.

Параметры по умолчанию: 20 потоков, разгон 30 с, длительность 180 с, ограничение 100 запросов/с
(Constant Throughput Timer). Все параметры переопределяются: `-Jhost -Jport -Jthreads -Jrampup
-Jduration -Jrps`.

```bash
docker compose up -d
./loadtest/run_load_test.sh                         # нужен JMeter в PATH или JMETER_HOME
# или через Docker, без установки JMeter:
JMETER_DOCKER=1 ./loadtest/run_load_test.sh
```

Результаты: [loadtest/results/SUMMARY.md](loadtest/results/SUMMARY.md) и HTML-отчёт JMeter
`loadtest/results/html/index.html`.

## Kubernetes (расширение)

Манифесты в [k8s/](k8s): Namespace, ConfigMap, Deployment (2 реплики, readiness/liveness по
`/health`, RollingUpdate), Service (NodePort 30080).

```bash
kind create cluster --name devops
docker build -t task-tracker:1.0.0 . && kind load docker-image task-tracker:1.0.0 --name devops
kubectl apply -f k8s/
kubectl -n task-tracker rollout status deploy/task-tracker
kubectl -n task-tracker port-forward svc/task-tracker 8080:80 &
curl localhost:8080/health

# обновление версии
docker build --build-arg APP_VERSION=1.1.0 -t task-tracker:1.1.0 . \
  && kind load docker-image task-tracker:1.1.0 --name devops
kubectl -n task-tracker set image deploy/task-tracker task-tracker=task-tracker:1.1.0
kubectl -n task-tracker set env deploy/task-tracker APP_VERSION=1.1.0
kubectl -n task-tracker rollout status deploy/task-tracker
kubectl -n task-tracker rollout undo deploy/task-tracker   # откат
```

## Демонстрация полного цикла

Изменение кода → CI → сборка образа → запуск → просмотр метрик:

1. Создать ветку, изменить код (например, добавить поле в ответ `/health`), обновить тест.
2. `git push` и открыть Pull Request → в Actions запускаются `lint`, `test`, `security`, `docker`;
   замечания Ruff отображаются аннотациями прямо в PR.
3. Слить PR в `main` → CI публикует `ghcr.io/pryvietmir/devops-final-project:latest` и `sha-<sha>`;
   для релиза поставить тег `vX.Y.Z`.
4. На целевой машине: `APP_IMAGE=ghcr.io/pryvietmir/devops-final-project APP_VERSION=latest docker compose up -d --no-build`.
5. `./scripts/smoke_test.sh` и/или `./loadtest/run_load_test.sh` → открыть Grafana и увидеть
   рост RPS, время ответа и новую версию в `/health`.

## Известные проблемы и решения

| Проблема | Причина | Решение |
|---|---|---|
| Данные задач пропадают после перезапуска | хранение в памяти | осознанное упрощение; для продакшена нужна БД (PostgreSQL) |
| Метрики «сбрасываются» после рестарта | счётчики живут в процессе | в PromQL используются `rate()`/`increase()`, устойчивые к сбросам |
| Gunicorn запущен с одним воркером | `prometheus-client` по умолчанию хранит метрики в памяти процесса | конкурентность обеспечивается потоками (`GUNICORN_THREADS`); для нескольких воркеров — multiprocess-режим `PROMETHEUS_MULTIPROC_DIR` |
| `429 Too Many Requests` при `docker pull` с Docker Hub | лимит анонимных скачиваний | `docker login` или зеркало: `docker pull mirror.gcr.io/prom/prometheus:v3.5.0 && docker tag ...` |
| Порт 8000/9090/3000 занят | другой процесс на хосте | переопределить `APP_PORT`, `PROMETHEUS_PORT`, `GRAFANA_PORT` в `.env` |
| `docker pull ghcr.io/...` → `denied` | пакет GHCR приватный | GitHub → Packages → package settings → Change visibility → Public |
| Grafana просит сменить пароль | первый вход под `admin/admin` | задать `GRAFANA_ADMIN_PASSWORD` в `.env` или нажать *Skip* |
| p95 в Grafana отличается от JMeter | Prometheus считает время обработки внутри приложения по гистограмме, JMeter — полное время с сетью | сравнивать тренды; точность квантилей зависит от границ корзин гистограммы |

## Источник

Приложение разработано с нуля для этого проекта (готовый проект не использовался).
