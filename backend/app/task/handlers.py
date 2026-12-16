"""任务处理器：把队列与具体业务解耦（将来平移到 Celery 时 handler 原样复用）。"""

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.resume import ParseTask
from app.services.parse_service import parse_one


def run_task(task_id: int) -> None:
    """执行一个解析任务（在新线程中运行，自带 session）。"""
    db = SessionLocal()
    try:
        parse_one(db, task_id)
    finally:
        db.close()


def retry_task(task_id: int, db: Session | None = None) -> bool:
    """把 failed 任务重置回 waiting 并累加重试次数；状态非 failed 返回 False。"""
    own = db is None
    if own:
        db = SessionLocal()
    try:
        task = db.get(ParseTask, task_id)
        if not task or task.status != "failed":
            return False
        task.status = "waiting"
        from app.models.resume import ResumeFile
        resume = db.get(ResumeFile, task.resume_id)
        resume.status = "waiting"
        resume.attempts = (resume.attempts or 0) + 1
        resume.error_message = None
        db.commit()
        return True
    finally:
        if own:
            db.close()
