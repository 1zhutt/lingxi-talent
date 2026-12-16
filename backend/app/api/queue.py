"""解析队列 Controller。"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.response import ok
from app.database import get_db
from app.exceptions.errors import bad_request
from app.task.handlers import retry_task
from app.task.queue import task_queue

router = APIRouter(prefix="/api/resumes/queue", tags=["queue"])


class ConcurrencyReq(BaseModel):
    concurrency: int


@router.post("/start", description="手动启动解析队列（服务启动时自动调用，一般无需手动触发）。")
async def start_queue():
    """手动启动解析队列（服务启动时自动调用，一般无需手动触发）。"""
    await task_queue.start()
    return ok({"running": True})


@router.post("/{task_id}/retry", description="重试失败的解析任务（仅 status=failed 可重试）。")
def retry(task_id: int):
    """重试失败的解析任务（仅 status=failed 的任务可重试）。"""
    if not retry_task(task_id):
        raise bad_request("仅失败任务可重试")
    return ok()


@router.delete("/{task_id}", description="删除单个解析任务（仅 waiting/failed 状态可删，parsing 中保护）。")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """删除单个解析任务（仅 waiting/failed 状态可删，parsing 中的保护）。"""
    from app.models.resume import ParseTask
    n = db.query(ParseTask).filter(ParseTask.id == task_id,
                                   ParseTask.status.in_(["waiting", "failed"])).delete()
    db.commit()
    if not n:
        raise bad_request("任务不存在或正在执行中")
    return ok()


@router.delete("", description="清空队列中所有 waiting 任务（批量作废）。")
def clear_queue(db: Session = Depends(get_db)):
    """清空队列中所有 waiting 任务（批量作废）。"""
    from app.models.resume import ParseTask
    n = db.query(ParseTask).filter(ParseTask.status == "waiting").update({"status": "failed"})
    db.commit()
    return ok({"cleared": n})


@router.patch("/settings", description="动态调整解析并发数（默认 1，Ollama 显存紧张时保持 1）。")
async def set_settings(req: ConcurrencyReq):
    """动态调整解析并发数（默认 1，Ollama 显存紧张时保持 1）。

    必须是 async：set_concurrency 内部用 asyncio.create_task 补 worker，
    同步路由会被 FastAPI 丢到线程池执行，拿不到事件循环而报 RuntimeError。
    """
    task_queue.set_concurrency(req.concurrency)
    return ok({"concurrency": task_queue.concurrency})
