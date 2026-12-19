import logging
import random
import time

from celery import Celery
from opentelemetry import metrics, trace

logger = logging.getLogger("app.worker")
logging.getLogger().setLevel(logging.INFO)

app = Celery("tasks")
app.config_from_object("app.celeryconfig")

tracer = trace.get_tracer("app.worker")
meter = metrics.get_meter("app.worker")

task_duration = meter.create_histogram(
    "app.task.duration",
    unit="s",
    description="Длительность выполнения Celery-задачи",
    # finer buckets than default for 1-10s tasks
    explicit_bucket_boundaries_advisory=[0.5, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 30],
)

DURATIONS = {"short": (1, 3), "medium": (3, 6), "long": (6, 10), "fail": (0.5, 1.5)}


@app.task(name="run_task")
def run_task(task_type: str) -> str:
    start = time.monotonic()
    status = "success"
    logger.info("task started", extra={"task_type": task_type})
    try:
        with tracer.start_as_current_span("simulate_work") as span:
            seconds = random.uniform(*DURATIONS[task_type])
            span.set_attribute("app.task.type", task_type)
            span.set_attribute("app.task.planned_seconds", round(seconds, 2))
            time.sleep(seconds)
            if task_type == "fail":
                raise RuntimeError("simulated failure in worker")
        logger.info("task finished", extra={"task_type": task_type, "seconds": round(seconds, 2)})
        return f"{task_type} done in {seconds:.1f}s"
    except Exception:
        status = "failure"
        logger.exception("task failed", extra={"task_type": task_type})
        raise
    finally:
        task_duration.record(
            time.monotonic() - start, {"task_type": task_type, "status": status}
        )
