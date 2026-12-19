# Observability

FastAPI + Celery + PostgreSQL + Redis с OpenTelemetry. Метрики, логи и трейсы собираются в Prometheus, Loki и Jaeger и показываются в Grafana.

За основу взят пример [liviaerxin/fastapi-celery-postgresql](https://github.com/liviaerxin/fastapi-celery-postgresql).

## Схема

```
api, worker ── OTLP ──▶ OTel Collector ──▶ Prometheus (метрики)
                                       ──▶ Loki       (логи)
                                       ──▶ Jaeger     (трейсы)
                                                  └──▶ Grafana
```

- `api` и `worker` запускаются через `opentelemetry-instrument`: автоинструментация FastAPI, Celery, SQLAlchemy, Redis и логов.
- Свои метрики: `app_tasks_created_total`, `app_tasks_finished_total`, `app_task_duration_seconds`.
- В логах есть `trace_id`, из лога в Grafana можно перейти в трейс и обратно.
- `loadgen` постоянно создаёт задачи, чтобы на графиках были данные.

## Запуск

```bash
docker compose up -d --build
```

| Сервис | Адрес |
|---|---|
| Приложение | http://localhost:8000 |
| Grafana | http://localhost:3000 (`admin` / `admin`) |
| Jaeger | http://localhost:16686 |
| Prometheus | http://localhost:9090 |
