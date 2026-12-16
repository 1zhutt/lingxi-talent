from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MatchResult(Base):
    """人×岗位匹配结果（含快照与逐条明细，保证可解释）。"""

    __tablename__ = "match_results"
    __table_args__ = (
        UniqueConstraint("job_profile_id", "parsed_resume_id", name="uq_match_job_resume"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_profile_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    parsed_resume_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    # 匹配时的岗位/候选人快照：后续条件被修改也不影响历史结果的可解释性
    job_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    resume_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    # 硬性条件是否全过，以及未过项清单（前端归因抽屉直接展示）
    hard_passed: Mapped[bool] = mapped_column(Boolean, default=True)
    hard_failed_items: Mapped[list] = mapped_column(JSON, default=list)
    # 规则分与 AI 软性分分别留存，便于解释"分数从哪里来"
    rule_score: Mapped[float] = mapped_column(Float, default=0)
    llm_score: Mapped[Optional[float]] = mapped_column(Float)
    condition_detail: Mapped[list] = mapped_column(JSON, default=list)
    total_score: Mapped[int] = mapped_column(Integer, default=0)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    # 面试流程状态机：screening(待筛) → scheduled(已约面) → interviewing(面试中) → passed/rejected
    pipeline_status: Mapped[str] = mapped_column(String(32), default="screening", index=True)
    matched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class MatchTask(Base):
    """批量匹配任务（进度）。"""

    __tablename__ = "match_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_profile_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    total: Mapped[int] = mapped_column(Integer, default=0)
    done: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
