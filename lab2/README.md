# Лаба 2 — Полный мониторинг маленького сервиса

## Цель

Сделать маленький простой сервис (сам или сгенерировать) и поднять для него полный мониторинг: метрики, логи и трейсы. Метрики и логи смотрим в Grafana, трейсы — отдельно в Jaeger. Это все три кита observability на одном своём сервисе.

### Инструменты:

- FastAPI — для создания небольшого HTTP-сервиса на Python.

- Docker — для упаковки приложения в контейнер.

- Docker Compose — для совместного запуска приложения и компонентов мониторинга.

- Prometheus — для сбора и хранения метрик.

- Grafana — для отображения метрик и логов.

- Loki — для хранения и поиска логов.

- [Promtail / Grafana Alloy] — для передачи логов в Loki.

- OpenTelemetry — для сбора информации о прохождении запросов через приложение.

- Jaeger — для просмотра трассировок.

- Alertmanager — для обработки срабатывающих оповещений.

### Запуск:

docker compose config

docker compose up -d --build

docker compose ps

docker compose logs -f app


*были проблемы с относительным расположением файлов и с портами, тк брала код из работ по контейнеризации

### Ссылки на сервисы: 

| FastAPI | http://localhost:8000 |
| --- | --- |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Loki | http://localhost:3100 |
| Alloy | http://localhost:12345 |
| Jaeger | http://localhost:16686 |
| Alertmanager |  http://localhost:9093 |


*было непонятно как настроить работать и настроить grafana, с этим помог gpt (интересно что теперь для инструкций он может добавлять скриншоты)

*интересно, что в графане нужна ссылка не на localhost, тк они находятся в одной сети, но разных контейнерах


| Rate | Запросы в сек | sum(rate(http_requests_total[1m])) |
| --- | --- | --- |
| Errors | Процент запросов в секунду | sum(rate(http_errors_total[5m]))/sum(rate(http_requests_total[5m]))* 100 |
| Duration | Процентиль времени ответа| histogram_quantile(0.95,sum by (le) (rate(http_request_duration_seconds_bucket[5m]))) |

Нажатии кнопок отражаются на соотвествующих графиках. 

### Проверка Loki и Alloy:

curl -i http://localhost:3100/ready

docker compose logs --tail=10 alloy

docker compose logs --tail=10 app

При инициализации ошибки через сайт на графике появляются отметки и в логах.

