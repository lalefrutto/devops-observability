from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    type: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    celery_task_id: Mapped[str] = mapped_column(String(64), unique=True)
    celery_task_status: Mapped[str] = mapped_column(String(16), default="PENDING")
    celery_task_result: Mapped[str | None] = mapped_column(String(255), nullable=True)
    celery_date_done: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
