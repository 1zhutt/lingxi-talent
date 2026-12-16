from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin


class TalentTag(Base, TimestampMixin):
    """受控标签库：画像打标只能从这里选。"""

    __tablename__ = "talent_tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="")
    description: Mapped[str] = mapped_column(String(500), default="")
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)


class TalentProfile(Base, TimestampMixin):
    """人才画像卡片（含语义向量）。"""

    __tablename__ = "talent_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 一份解析结果对应一张画像，重新生成时原地覆盖
    parsed_resume_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    candidate_name: Mapped[str] = mapped_column(String(128), default="")
    profile_title: Mapped[str] = mapped_column(String(255), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    # 优势/待提升为字符串数组，abilities 为 {维度: 0-100} 的六维评分
    strengths: Mapped[list] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list)
    abilities: Mapped[dict] = mapped_column(JSON, default=dict)
    dimensions: Mapped[list] = mapped_column(JSON, default=list)
    # 关联 talent_tags.id，只能来自受控标签库
    tag_ids: Mapped[list] = mapped_column(JSON, default=list)
    recommendation: Mapped[str] = mapped_column(Text, default="")
    # 语义检索向量；HashEmbeddings 降级模式同样会写入
    embedding: Mapped[Optional[list]] = mapped_column(JSON)
    embedding_model: Mapped[Optional[str]] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)
    # ===== 智能测评结果（可选，没做过评测的候选人为空）=====
    # 最近一次测评的综合分（各维度按权重合成）
    assessment_score: Mapped[Optional[float]] = mapped_column(Float)
    # 最近一次测评的各维度分：{"技术深度": 80, ...}
    assessment_dimensions: Mapped[Optional[dict]] = mapped_column(JSON)
    # 画像分与测评分的合成权重：最终能力 = beta*画像 + (1-beta)*评测
    assessment_beta: Mapped[float] = mapped_column(Float, default=0.7)
    last_assessment_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
