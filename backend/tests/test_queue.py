"""队列状态机最小测试：认领、并发安全、重试。"""

from app.models.resume import ParseTask, ResumeFile
from app.task.queue import TaskQueue


def _add(db, n):
    for i in range(n):
        r = ResumeFile(filename=f"r{i}.txt", stored_path=f"uploads/x{i}.txt", status="waiting")
        db.add(r)
        db.flush()
        db.add(ParseTask(resume_id=r.id, status="waiting"))
    db.commit()


def test_claim_next_state_machine(db):
    q = TaskQueue()
    _add(db, 2)
    t1 = q.claim_next(db)
    assert t1 is not None
    task = db.get(ParseTask, t1)
    assert task.status == "parsing"
    t2 = q.claim_next(db)
    assert t2 is not None and t2 != t1
    assert q.claim_next(db) is None  # 没有第三份


def test_claim_is_lease_based(db):
    """认领采用条件更新：已被抢走的任务不会二次认领。"""
    q = TaskQueue()
    _add(db, 1)
    task = db.query(ParseTask).first()
    tid = task.id
    # 模拟另一 worker 抢先
    db.query(ParseTask).filter(ParseTask.id == tid,
                               ParseTask.status == "waiting").update({"status": "parsing"})
    db.commit()
    assert q.claim_next(db) is None


def test_retry_flow(db):
    from app.task.handlers import retry_task
    q = TaskQueue()
    _add(db, 1)
    tid = q.claim_next(db)
    task = db.get(ParseTask, tid)
    task.status = "failed"
    resume = db.get(ResumeFile, task.resume_id)
    resume.status = "failed"
    db.commit()
    assert retry_task(tid, db) is True
    db.expire_all()
    assert db.get(ParseTask, tid).status == "waiting"
    assert db.get(ResumeFile, task.resume_id).attempts == 1
