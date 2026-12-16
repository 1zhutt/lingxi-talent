"""智能测评相关模型：题库 + 测评记录。

设计说明：
- QuestionBank 是受控题库，题目按六维之一归类，便于把评测分映射到画像能力维度。
- Assessment 是一次测评会话，快照题目与作答，评分后回写 dimension_scores。
- 题型只有 choice（选择）和 subjective（主观），不做编码题，避免本机执行代码的安全风险。
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin

# 题型：choice=选择题（含单选/多选，用 is_multi 区分），subjective=主观题
QUESTION_TYPES = ("choice", "subjective")


class QuestionBank(Base, TimestampMixin):
    """题库：每个题目归到一个能力维度，供组卷时按维度抽取。"""

    __tablename__ = "question_bank"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 能力维度：六维之一（技术深度/工程实践/...），与画像六维对齐才能合成
    dimension: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    question_type: Mapped[str] = mapped_column(String(16), nullable=False)
    # 题干
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # 选择题选项：[{"key":"A","text":"..."}, ...]，主观题为空
    options: Mapped[Optional[list]] = mapped_column(JSON)
    # 选择题标准答案：单选为 "A"，多选为 ["A","C"]；主观题为参考答案要点（字符串或数组）
    answer: Mapped[Optional[object]] = mapped_column(JSON)
    # 选择题是否多选
    is_multi: Mapped[bool] = mapped_column(default=False)
    # 难度 1-5
    difficulty: Mapped[int] = mapped_column(Integer, default=3)
    # 标签，便于按岗位/方向筛选
    tags: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)


class Assessment(Base, TimestampMixin):
    """一次测评会话：从题库组卷 → 候选人作答 → 评分 → 回写画像。"""

    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    job_id: Mapped[Optional[int]] = mapped_column(Integer)
    # 题目快照：[{"id","dimension","type","content","options","is_multi","answer","difficulty"}, ...]
    questions: Mapped[list] = mapped_column(JSON, default=list)
    # 作答：{question_id: "A" 或 "答案文本"}
    answers: Mapped[Optional[dict]] = mapped_column(JSON)
    # 每题得分明细：{question_id: {"score":0-100,"reason":"..."}}
    question_scores: Mapped[Optional[dict]] = mapped_column(JSON)
    # 各维度平均分：{"技术深度": 80, ...}
    dimension_scores: Mapped[Optional[dict]] = mapped_column(JSON)
    total_score: Mapped[Optional[float]] = mapped_column(Float)
    # 画像与评测的合成权重（0-1）：最终能力 = beta*画像 + (1-beta)*评测
    beta: Mapped[float] = mapped_column(Float, default=0.7)
    status: Mapped[str] = mapped_column(String(32), default="in_progress", index=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
