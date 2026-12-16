from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin


class ResumeFile(Base, TimestampMixin):
    """上传的简历文件 + 解析状态（队列入口）。"""

    __tablename__ = "resume_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    # 相对存储路径（storage/uploads/年/月/uuid.ext），下载时经 storage.abs_path 还原
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[Optional[str]] = mapped_column(String(120))
    size_bytes: Mapped[Optional[int]] = mapped_column(BigInteger)
    # 上传时可选关联的岗位，用于定向匹配
    job_profile_id: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    # waiting → parsing → completed / failed（软删除为 deleted）
    status: Mapped[str] = mapped_column(String(32), default="waiting", index=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class ParseTask(Base, TimestampMixin):
    """解析任务（状态机、重试、优先级）。"""

    __tablename__ = "parse_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(32), default="waiting", index=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    claimed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class ParseLog(Base):
    """解析过程日志。"""

    __tablename__ = "parse_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    task_id: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_error: Mapped[Optional[str]] = mapped_column(Text)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)


class ParsedResume(Base, TimestampMixin):
    """AI 抽取出的结构化简历。"""

    __tablename__ = "parsed_resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    gender: Mapped[Optional[str]] = mapped_column(String(32))
    age: Mapped[Optional[int]] = mapped_column(Integer)
    education: Mapped[Optional[str]] = mapped_column(String(120))
    major: Mapped[Optional[str]] = mapped_column(String(120))
    skills: Mapped[list] = mapped_column(JSON, default=list)
    years_experience: Mapped[int] = mapped_column(Integer, default=0)
    strengths: Mapped[str] = mapped_column(Text, default="")
    resume_content: Mapped[str] = mapped_column(Text, default="")
    raw_json: Mapped[dict] = mapped_column(JSON, default=dict)
