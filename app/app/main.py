import logging

from celery.result import AsyncResult
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from opentelemetry import metrics
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, schemas
from .database import SessionLocal, engine
from .tasks import app as celery_app
from .tasks import run_task

logger = logging.getLogger("app.api")
logging.getLogger().setLevel(logging.INFO)

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI + Celery + OpenTelemetry")

meter = metrics.get_meter("app.api")
tasks_created = meter.create_counter(
    "app.tasks.created", unit="1", description="Количество созданных задач"
)
tasks_finished = meter.create_counter(
    "app.tasks.finished", unit="1", description="Количество завершённых задач"
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(INDEX_HTML)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/tasks", status_code=201, response_model=schemas.Task)
def create_task(task: schemas.TaskIn, db: Session = Depends(get_db)):
    result = run_task.delay(task.type.value)
    db_task = models.Task(type=task.type.value, celery_task_id=result.id)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    tasks_created.add(1, {"task_type": task.type.value})
    logger.info("task created", extra={"task_id": db_task.id, "task_type": task.type.value})
    return db_task


@app.get("/tasks", response_model=list[schemas.Task])
def list_tasks(limit: int = 20, db: Session = Depends(get_db)):
    stmt = select(models.Task).order_by(models.Task.id.desc()).limit(limit)
    return db.scalars(stmt).all()


@app.get("/tasks/{task_id}", response_model=schemas.Task)
def read_task(task_id: int, db: Session = Depends(get_db)):
    db_task = db.get(models.Task, task_id)
    if db_task is None:
        logger.warning("task not found", extra={"task_id": task_id})
        raise HTTPException(status_code=404, detail="Task not found")

    if db_task.celery_task_status not in ("SUCCESS", "FAILURE"):
        result = AsyncResult(db_task.celery_task_id, app=celery_app)
        db_task.celery_task_status = result.status
        if result.ready():
            db_task.celery_task_result = str(result.result)[:255]
            db_task.celery_date_done = result.date_done
            tasks_finished.add(1, {"task_type": db_task.type, "status": result.status})
            logger.info(
                "task status synced",
                extra={"task_id": task_id, "status": result.status},
            )
        db.commit()
        db.refresh(db_task)
    return db_task


INDEX_HTML = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>FastAPI + Celery + OpenTelemetry</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 2rem; }
    button { margin-right: .5rem; padding: .4rem 1rem; }
    table { border-collapse: collapse; margin-top: 1rem; }
    td, th { border: 1px solid #ccc; padding: .3rem .6rem; }
  </style>
</head>
<body>
  <h1>FastAPI + Celery + OpenTelemetry</h1>
  <p>Создать задачу:</p>
  <button onclick="create('short')">Short</button>
  <button onclick="create('medium')">Medium</button>
  <button onclick="create('long')">Long</button>
  <button onclick="create('fail')">Fail</button>
  <table>
    <thead><tr><th>ID</th><th>Type</th><th>Status</th><th>Result</th><th>Done</th></tr></thead>
    <tbody id="tasks"></tbody>
  </table>
<script>
async function create(type) {
  const r = await fetch('/tasks', {method: 'POST', headers: {'Content-Type': 'application/json'},
                                   body: JSON.stringify({type})});
  const task = await r.json();
  const row = document.getElementById('tasks').insertRow(0);
  poll(task.id, row);
}
async function poll(id, row) {
  const t = await (await fetch('/tasks/' + id)).json();
  row.innerHTML = `<td>${t.id}</td><td>${t.type}</td><td>${t.celery_task_status}</td>` +
                  `<td>${t.celery_task_result ?? ''}</td><td>${t.celery_date_done ?? ''}</td>`;
  if (!['SUCCESS', 'FAILURE'].includes(t.celery_task_status)) setTimeout(() => poll(id, row), 1000);
}
</script>
</body>
</html>
"""
