from sqlalchemy import JSON, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin


class JobProfile(Base, TimestampMixin):
    """岗位招聘条件。"""

    __tablename__ = "job_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    # 硬性条件：{min_education, min_years, required_skills}
    hard_conditions: Mapped[dict] = mapped_column(JSON, default=dict)
    # 评分规则：[{dim, weight, desc}]，权重合计必须为 100
    score_rules: Mapped[list] = mapped_column(JSON, default=list)
    # 合格线：总分 ≥ 该值且硬性条件全过才算通过
    passing_threshold: Mapped[int] = mapped_column(Integer, default=70)
    extra_prompt: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)
