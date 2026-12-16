# REPORT — итоговый проект по DevOps

**Проект:** построение DevOps-процесса для REST-сервиса Task Tracker
**Автор:** Матвей Дружинин
**Репозиторий:** https://github.com/pryvietmir/devops-final-project

Ниже собраны прямые ссылки на доказательства выполнения всех обязательных требований
(раздел 7 задания) и выбранных расширений.

## Чек-лист обязательных требований

| № | Требование | Доказательство |
|---|---|---|
| 1 | Код в публичном Git-репозитории | [github.com/pryvietmir/devops-final-project](https://github.com/pryvietmir/devops-final-project), [история коммитов](https://github.com/pryvietmir/devops-final-project/commits/main), [ветки](https://github.com/pryvietmir/devops-final-project/branches) |
| 2 | Нет секретов в репозитории | [.gitignore](.gitignore), [.env.example](.env.example), [раздел 2](#2-отсутствие-секретов) |
| 3 | README с инструкцией по запуску | [README → Быстрый старт](README.md#быстрый-старт-docker-compose) |
| 4 | ≥ 2 HTTP-эндпоинта, включая `/health` | [README → Примеры запросов](README.md#примеры-запросов), [scripts/smoke_test.sh](scripts/smoke_test.sh) |
| 5 | CI при push/PR в `main` | [Вкладка Actions](https://github.com/pryvietmir/devops-final-project/actions), [ci.yml](.github/workflows/ci.yml) |
| 6 | Статический анализ | [Ruff в pyproject.toml](pyproject.toml), job `lint` в [ci.yml](.github/workflows/ci.yml), [раздел 6](#6-статический-анализ) |
| 7 | Запуск одной командой `docker compose up` | [docker-compose.yml](docker-compose.yml), [Dockerfile](Dockerfile) |
| 8 | Образ версионирован и опубликован | [GHCR-пакет](https://github.com/pryvietmir/devops-final-project/pkgs/container/devops-final-project), [Releases](https://github.com/pryvietmir/devops-final-project/releases), [раздел 8](#8-версионирование-и-публикация) |
| 9 | Метрики и дашборд в Grafana | [prometheus.yml](monitoring/prometheus/prometheus.yml), [grafana/dashboards](monitoring/grafana/dashboards/task-tracker.json), [скриншот](docs/screenshots/grafana-dashboard.png) |
| 10 | Нагрузочное тестирование с отчётом | [load_test.jmx](loadtest/load_test.jmx), [SUMMARY.md](loadtest/results/SUMMARY.md) |

---

## 1. Исходный код в Git

- Публичный репозиторий: https://github.com/pryvietmir/devops-final-project
- Работа велась в ветках (`feature/*`, `ci/*`, `monitoring/*` и т. д.), которые сливались в `main`
  merge-коммитами — это видно в `git log --graph`.
- Приложение написано с нуля (Python 3.12 + Flask), готовый проект не использовался.

## 2. Отсутствие секретов

- [.gitignore](.gitignore) исключает `.env`, `*.env`, ключи `*.pem`/`*.key`, виртуальные окружения
  и кэши.
- Конфигурация передаётся через переменные окружения; в репозитории только шаблон
  [.env.example](.env.example) без реальных значений.
- В CI используется только встроенный `secrets.GITHUB_TOKEN` (для публикации в GHCR) —
  пользовательских секретов не требуется. Скриншот раздела *Settings → Secrets and variables →
  Actions*: [docs/screenshots/github-secrets.png](docs/screenshots/github-secrets.png).
- Проверка истории на секреты: `git log -p | grep -iE "password|secret|token|api_key"` находит
  только имена переменных (`GRAFANA_ADMIN_PASSWORD`, `secrets.GITHUB_TOKEN`), но не значения.

## 3. Документация

[README.md](README.md): архитектура, инструменты, API, запуск через Docker Compose, конфигурация,
локальная разработка, CI/CD, версионирование, мониторинг, нагрузочное тестирование, Kubernetes,
демонстрация полного цикла, известные проблемы.

## 4. HTTP-эндпоинты

```bash
$ curl -s http://localhost:8000/health
{"status":"ok","uptime_seconds":19.91,"version":"1.0.0"}

$ curl -s -X POST http://localhost:8000/api/tasks -H 'Content-Type: application/json' -d '{"title":"hello"}'
{"created_at":"2026-12-16T12:43:51.826780+00:00","description":"","done":false,"id":1,"title":"hello","updated_at":"2026-12-16T12:43:51.826793+00:00"}
```

Проверка всех основных сценариев (CRUD, валидация, 404, `/metrics`) после развёртывания:

```
$ ./scripts/smoke_test.sh
PASS  GET /health (HTTP 200)
PASS  GET /api/tasks (HTTP 200)
PASS  POST /api/tasks (HTTP 201)
PASS  GET /api/tasks/17 (HTTP 200)
PASS  PUT /api/tasks/17 (HTTP 200)
PASS  POST /api/tasks (invalid) (HTTP 400)
PASS  DELETE /api/tasks/17 (HTTP 204)
PASS  GET /api/tasks/17 (deleted) (HTTP 404)
PASS  GET /metrics (HTTP 200)
All 9 checks passed against http://localhost:8000
```

Этот же скрипт выполняется в CI против собранного контейнера (шаг *Smoke test container*).

## 5. CI

- Workflow: [.github/workflows/ci.yml](.github/workflows/ci.yml), триггеры — `push` в `main`,
  `pull_request` в `main`, теги `v*.*.*`, ручной запуск.
- Jobs: `lint` (Ruff) → `test` (pytest, 11 тестов, покрытие) → `security` (pip-audit) →
  `docker` (сборка, smoke-тест, `docker save`, публикация в GHCR).
- Артефакты каждого запуска: `ruff-report`, `test-reports` (JUnit + coverage),
  `docker-image-<version>` (образ в `.tar.gz`).
- История запусков: https://github.com/pryvietmir/devops-final-project/actions
- **Падение CI при ошибке:** в ветке `demo/failing-test` намеренно сломан тест. Pull Request
  [#1](https://github.com/pryvietmir/devops-final-project/pull/1) показывает красный CI: job `test`
  падает, а job `docker` (сборка и публикация образа) не запускается. PR не сливается.

## 6. Статический анализ

- Инструмент: **Ruff** (правила `E, W, F, I, B, UP, S, C4, SIM, N`, включая проверки безопасности
  `S` из Bandit), конфигурация — секция `[tool.ruff]` в [pyproject.toml](pyproject.toml).
- В CI выполняются `ruff check --output-format=github` (замечания появляются аннотациями в коде
  PR и на странице запуска) и `ruff format --check`; JSON-отчёт сохраняется артефактом `ruff-report`.
- **Пример аннотаций:** ветка `demo/lint-error` с неиспользуемым импортом (`F401`) и вызовом
  `eval` (`S307`). В Pull Request [#2](https://github.com/pryvietmir/devops-final-project/pull/2/files)
  замечания Ruff видны аннотациями прямо в diff, job `lint` красный. PR не сливается.
- Найденные и исправленные проблемы в ходе разработки:
  - `UP017` (`datetime.UTC` alias) — не применимо: проект поддерживает Python 3.10, где `datetime.UTC`
    отсутствует, поэтому `target-version = "py310"`;
  - `S104` (bind на `0.0.0.0`) в `app/main.py` оставлен осознанно с `# noqa: S104`: сервис работает
    в контейнере и должен слушать все интерфейсы.
- Дополнительно (расширение 5.3): **pip-audit** обнаружил уязвимость `PYSEC-2026-2151` во
  Flask 3.1.2 — устранено обновлением до Flask 3.1.3; теперь `No known vulnerabilities found`.

## 7. Docker Compose

- [Dockerfile](Dockerfile): multi-stage сборка на `python:3.12-slim`, запуск от непривилегированного
  пользователя, `HEALTHCHECK` по `/health`, OCI-метки с версией и commit SHA.
- [docker-compose.yml](docker-compose.yml): `app` + `prometheus` + `grafana`, вся конфигурация
  через переменные окружения (`.env`).
- Запуск: `docker compose up -d` (или `docker-compose up -d`), проверка — `docker compose ps`
  (статус `healthy`) и `./scripts/smoke_test.sh`.

```
$ docker compose ps --format '{{.Name}} {{.Status}}'
grafana Up 20 seconds
prometheus Up 20 seconds
task-tracker Up 20 seconds (healthy)
```

## 8. Версионирование и публикация

- SemVer, релиз = git-тег `vX.Y.Z` (+ GitHub Release через [release.yml](.github/workflows/release.yml)).
- Теги образа: `X.Y.Z`, `X.Y`, `latest` (main), `sha-<commit>` — связь образа с исходным кодом.
  Также `org.opencontainers.image.revision` = полный SHA коммита.
- Пакет: https://github.com/pryvietmir/devops-final-project/pkgs/container/devops-final-project

```bash
docker pull ghcr.io/pryvietmir/devops-final-project:1.0.0
docker image inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' \
  ghcr.io/pryvietmir/devops-final-project:1.0.0      # SHA коммита, из которого собран образ
APP_IMAGE=ghcr.io/pryvietmir/devops-final-project APP_VERSION=1.0.0 docker compose up -d --no-build
curl -s localhost:8000/health                   # {"status":"ok",...,"version":"1.0.0"}
```

- Альтернатива без реестра: артефакт CI `docker-image-<version>` (`docker load < file.tar.gz`).

## 9. Мониторинг

- Метрики приложения: `/metrics` ([app/metrics.py](app/metrics.py)).
- Prometheus: [monitoring/prometheus/prometheus.yml](monitoring/prometheus/prometheus.yml), правила
  алертов [alerts.yml](monitoring/prometheus/alerts.yml).
- Grafana: datasource и дашборд подключаются автоматически
  ([provisioning](monitoring/grafana/provisioning), [dashboards](monitoring/grafana/dashboards/task-tracker.json)).
- Показатели дашборда: количество запросов (RPS, всего, по эндпоинтам), время ответа (p50/p95/p99,
  среднее по эндпоинтам), ошибки (доля 5xx, 4xx/5xx по статусам), доступность (`up`, % за период).

Дашборд во время нагрузочного теста:

![Grafana dashboard](docs/screenshots/grafana-dashboard.png)

Цели Prometheus (`task-tracker` — UP):

![Prometheus targets](docs/screenshots/prometheus-targets.png)

## 10. Нагрузочное тестирование

- Сценарий: [loadtest/load_test.jmx](loadtest/load_test.jmx) (JMeter 5.6.3), запуск —
  [loadtest/run_load_test.sh](loadtest/run_load_test.sh).
- Полный отчёт и анализ: [loadtest/results/SUMMARY.md](loadtest/results/SUMMARY.md),
  HTML-отчёт JMeter: [loadtest/results/html/index.html](loadtest/results/html/index.html).

| Тест | Потоки | Длительность | Интенсивность | Запросов | Ошибки | Среднее | p95 | p99 | RPS |
|---|---|---|---|---|---|---|---|---|---|
| Базовый | 20 | 180 с | 100 RPS (лимит) | 18010 | 0 % | 1.54 мс | 3 мс | 11 мс | 100.1 |
| Стресс | 50 | 60 с | без лимита | 106419 | 0 % | 25.8 мс | 31 мс | 35 мс | 1772 |

Prometheus за окно базового теста: ≈ 18185 запросов, пиковый RPS 100.4, 0 ответов 5xx, `up = 1`
на протяжении всего теста — результаты совпадают с JMeter (детали в SUMMARY.md).

![JMeter report](docs/screenshots/jmeter-report.png)

---

## Расширения

### 5.1 Kubernetes

Манифесты [k8s/](k8s): Namespace, ConfigMap, Deployment (2 реплики, probes, RollingUpdate),
Service (NodePort). Развёрнуто в kind, продемонстрировано обновление 1.0.0 → 1.1.0:
[docs/k8s-demo.md](docs/k8s-demo.md).

### 5.2 Расширение CI/CD

- Сборка и публикация образа в GHCR автоматически при пуше тега `v*.*.*`, GitHub Release —
  [release.yml](.github/workflows/release.yml).
- Проверки перед публикацией: публикация выполняется только после успешных `lint` и `test` и
  smoke-теста собранного контейнера.

### 5.3 Безопасность

- Правила безопасности Ruff (`S`, аналог Bandit).
- `pip-audit` в CI (job `security`): найдена и устранена `PYSEC-2026-2151` (Flask 3.1.2 → 3.1.3).
- Контейнер работает от пользователя без root (`uid 10001`), в Kubernetes — `runAsNonRoot`.

### 5.5 Оповещения и восстановление

Правила [alerts.yml](monitoring/prometheus/alerts.yml): `TaskTrackerDown`, `TaskTrackerHighErrorRate`,
`TaskTrackerHighLatency`. Проверка: `docker compose stop app` → через 30 с алерт `TaskTrackerDown`
в состоянии *Firing*, дашборд показывает DOWN; `docker compose start app` → восстановление,
`up = 1`, алерт неактивен.

| Алерт Firing | Дашборд при недоступности |
|---|---|
| ![alert](docs/screenshots/prometheus-alert-firing.png) | ![down](docs/screenshots/grafana-app-down.png) |

## Демонстрация полного цикла

Изменение кода → CI → сборка образа → запуск → метрики:
[README → Демонстрация полного цикла](README.md#демонстрация-полного-цикла).
Пример: коммит в `main` → [запуск CI](https://github.com/pryvietmir/devops-final-project/actions/workflows/ci.yml)
→ образ `ghcr.io/pryvietmir/devops-final-project:sha-<commit>` / `latest` в
[GHCR](https://github.com/pryvietmir/devops-final-project/pkgs/container/devops-final-project)
→ `APP_IMAGE=ghcr.io/pryvietmir/devops-final-project APP_VERSION=latest docker compose up -d --no-build`
→ `./loadtest/run_load_test.sh` → метрики в Grafana.

## Известные проблемы

См. [README → Известные проблемы и решения](README.md#известные-проблемы-и-решения).
