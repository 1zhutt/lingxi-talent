"""进程内异步任务队列（替代 Celery）：消费 parse_tasks 表，状态持久化、重启可恢复。"""

import asyncio
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.resume import ParseTask

DEFAULT_CONCURRENCY = 1


class TaskQueue:
    def __init__(self):
        self.concurrency = DEFAULT_CONCURRENCY
        self._workers: list[asyncio.Task] = []
        self._stop = asyncio.Event()
        self._poll_interval = 2.0

    # ---- 生命周期（随 FastAPI lifespan 启停）----
    async def start(self) -> None:
        """启动队列：先恢复中断任务，再按并发数拉起工作协程。"""
        self._stop.clear()
        self._recover_interrupted()
        self._spawn_workers()

    def _recover_interrupted(self) -> None:
        """进程重启后，把上次中断在 parsing 的任务退回 waiting。"""
        db = SessionLocal()
        try:
            n = db.query(ParseTask).filter(ParseTask.status == "parsing").update(
                {"status": "waiting"})
            db.commit()
            if n:
                print(f"[queue] recovered {n} interrupted tasks")
        finally:
            db.close()

    def _spawn_workers(self) -> None:
        """按当前并发数创建 worker 协程。"""
        for i in range(self.concurrency):
            self._workers.append(asyncio.create_task(self._worker(i + 1), name=f"queue-worker-{i}"))

    async def stop(self) -> None:
        """停止队列：置停止标记并取消所有 worker。"""
        self._stop.set()
        for w in self._workers:
            w.cancel()
        self._workers.clear()

    def set_concurrency(self, n: int) -> None:
        """运行时调整并发（1-4）：增加则补 worker，减少则取消多余 worker。"""
        n = max(1, min(n, 4))
        if n == self.concurrency:
            return
        self.concurrency = n
        current = len(self._workers)
        if n > current:
            for i in range(n - current):
                self._workers.append(asyncio.create_task(self._worker(current + i + 1)))
        else:
            for w in self._workers[n:]:
                w.cancel()
            self._workers = self._workers[:n]

    # ---- 认领与执行 ----
    def claim_next(self, db: Session) -> Optional[int]:
        """乐观认领一个 waiting 任务（并发安全：条件更新校验行数）。"""
        task = db.query(ParseTask).filter(ParseTask.status == "waiting").order_by(
            ParseTask.priority.desc(), ParseTask.id.asc()).first()
        if not task:
            return None
        updated = db.query(ParseTask).filter(
            ParseTask.id == task.id, ParseTask.status == "waiting").update(
            {"status": "parsing", "claimed_at": datetime.now()})
        db.commit()
        return task.id if updated else None

    async def _worker(self, idx: int) -> None:
        """worker 主循环：认领任务 → 线程池执行 → 空闲时轮询等待。"""
        from app.task.handlers import run_task
        while not self._stop.is_set():
            db = SessionLocal()
            try:
                task_id = self.claim_next(db)
            finally:
                db.close()
            if task_id is None:
                try:
                    await asyncio.wait_for(self._stop.wait(), timeout=self._poll_interval)
                except asyncio.TimeoutError:
                    pass
                continue
            try:
                # 解析是同步重活（文件+模型），放线程池避免阻塞事件循环
                await asyncio.to_thread(run_task, task_id)
            except Exception as e:  # noqa: worker 兜底，单任务失败不拖垮队列
                print(f"[queue-{idx}] task {task_id} crashed: {e}")

    # ---- 队列快照 ----
    def snapshot(self, db: Session) -> dict:
        """队列实时快照：状态计数 + 最近 200 条任务（前端每 2 秒轮询）。"""
        from app.models.resume import ResumeFile
        rows = db.query(ParseTask, ResumeFile).join(
            ResumeFile, ResumeFile.id == ParseTask.resume_id).filter(
            ResumeFile.status != "deleted").order_by(ParseTask.id.desc()).limit(200).all()
        items = []
        for t, r in rows:
            items.append({"task_id": t.id, "resume_id": r.id, "filename": r.filename,
                          "status": t.status, "attempts": r.attempts,
                          "error_message": r.error_message})
        counts = {}
        for s in ("waiting", "parsing", "completed", "failed"):
            counts[s] = db.query(ParseTask).filter(ParseTask.status == s).count()
        return {"settings": {"concurrency": self.concurrency},
                "running": counts["parsing"], "waiting": counts["waiting"],
                "failed": counts["failed"], "completed": counts["completed"],
                "items": items}


task_queue = TaskQueue()
