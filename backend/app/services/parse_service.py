"""解析编排服务：取文本 → 调 ResumeExtractAgent → 写 parsed_resumes + parse_logs → 画像钩子。"""

import threading
import time

from sqlalchemy.orm import Session

from app.agent.resume_agent import ResumeExtractAgent
from app.models.resume import ParsedResume, ParseLog, ParseTask, ResumeFile
from app.services.resume_service import find_duplicate_contacts
from app.services.text_extract import extract_text

_agent: ResumeExtractAgent | None = None

# 自动画像的并发上限：批量上传时每份简历都会起一个线程跑画像，
# 不加限制会一次性打爆 Ollama；用信号量把同时跑的画像数控制在 2，线程本身仍是 daemon
_PROFILE_CONCURRENCY = 2
_profile_sem = threading.BoundedSemaphore(_PROFILE_CONCURRENCY)


def get_agent() -> ResumeExtractAgent:
    """进程内单例复用解析 Agent，避免每次任务都重建 LLM 链。"""
    global _agent
    if _agent is None:
        _agent = ResumeExtractAgent()
    return _agent


def log(db: Session, resume_id: int, task_id: int, status: str, message: str,
        duration_ms: int | None = None, raw_error: str | None = None) -> None:
    """写一条解析日志（不提交事务，由调用方统一 commit）。"""
    db.add(ParseLog(resume_id=resume_id, task_id=task_id, status=status,
                    message=message, duration_ms=duration_ms, raw_error=raw_error))


def parse_one(db: Session, task_id: int) -> bool:
    """解析单个任务（同步函数，由队列在工作线程中调用）。返回是否成功。"""
    task = db.get(ParseTask, task_id)
    if not task:
        return False
    resume = db.get(ResumeFile, task.resume_id)
    t0 = time.monotonic()
    log(db, resume.id, task.id, "parsing", "开始解析")
    db.commit()
    try:
        # 1) 按文件类型抽取纯文本（PDF 走 pdfplumber / DOCX 走 python-docx）
        text = extract_text(resume.stored_path, resume.filename)
        if not text.strip():
            raise ValueError("未能从文件中提取到文本")
        # 2) AI 结构化抽取，内部含规则兜底
        fields = get_agent().run(text)
        dur = int((time.monotonic() - t0) * 1000)

        # 3) 写入结构化结果（同一份简历重复解析时复用原记录）
        parsed = db.query(ParsedResume).filter(ParsedResume.resume_id == resume.id).first()
        if not parsed:
            parsed = ParsedResume(resume_id=resume.id)
            db.add(parsed)
        parsed.name = fields.name or parsed.name or "未知"
        parsed.phone = fields.phone
        parsed.email = fields.email
        parsed.gender = fields.gender
        parsed.age = fields.age
        parsed.education = fields.education
        parsed.major = fields.major
        parsed.skills = fields.skills
        parsed.years_experience = fields.years_experience
        parsed.strengths = fields.strengths
        parsed.resume_content = text[:30000]
        parsed.raw_json = fields.model_dump()
        db.commit()

        # 4) 解析后按电话/邮箱查重，仅提示不影响入库
        dup_id = find_duplicate_contacts(db, fields, resume.id)
        msg = f"解析成功，用时 {dur}ms"
        if dup_id:
            msg += f"；疑似与简历 {dup_id} 重复（同电话/邮箱）"
        log(db, resume.id, task.id, "completed", msg, duration_ms=dur)

        resume.status = "completed"
        resume.error_message = None
        task.status = "completed"
        task.finished_at = None
        db.commit()

        # 5) 解析成功后异步触发画像生成：
        #    - 独立线程 + 独立 session，画像的 AI 调用再慢也不会卡住解析 worker
        #    - 线程内异常由 on_resume_parsed 自行吞掉，不影响解析结果
        try:
            from app.database import SessionLocal
            from app.services.profile_service import on_resume_parsed

            def _auto_profile(pid: int) -> None:
                # 信号量限流：同一时刻最多 _PROFILE_CONCURRENCY 个画像在跑，避免 Ollama 过载
                with _profile_sem:
                    sdb = SessionLocal()
                    try:
                        on_resume_parsed(sdb, pid)
                    finally:
                        sdb.close()

            threading.Thread(target=_auto_profile, args=(parsed.id,),
                             daemon=True, name=f"auto-profile-{parsed.id}").start()
        except ImportError:
            pass
        return True
    except Exception as e:
        # 任一环节失败都回滚并落 failed 状态，供前端重试与日志排查
        db.rollback()
        dur = int((time.monotonic() - t0) * 1000)
        resume.status = "failed"
        resume.error_message = str(e)[:500]
        task.status = "failed"
        log(db, resume.id, task.id, "failed", f"解析失败: {e}",
            duration_ms=dur, raw_error=repr(e))
        db.commit()
        return False
