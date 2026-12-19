from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class TaskType(str, Enum):
    short = "short"
    medium = "medium"
    long = "long"
    fail = "fail"


class TaskIn(BaseModel):
    type: TaskType


class Task(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: TaskType
    created_at: datetime
    celery_task_id: str
    celery_task_status: str | None = None
    celery_task_result: str | None = None
    celery_date_done: datetime | None = None
