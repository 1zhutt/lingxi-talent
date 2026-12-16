"""岗位条件相关 DTO：硬性条件、评分规则、创建/更新请求体。"""

from typing import Optional

from pydantic import BaseModel, Field


class HardConditions(BaseModel):
    """硬性门槛：不满足任一项直接判未通过（命中即淘汰）。"""

    min_education: Optional[str] = None   # 大专/本科/硕士/博士
    min_years: int = 0                    # 最低工作年限
    required_skills: list[str] = Field(default_factory=list)  # 必选技能


class ScoreRule(BaseModel):
    """单个评分维度的权重与说明；所有维度权重合计必须为 100。"""

    dim: str
    weight: int
    desc: str = ""


class JobUpsert(BaseModel):
    """新建/编辑岗位的请求体。"""

    name: str
    hard_conditions: HardConditions = HardConditions()
    score_rules: list[ScoreRule] = Field(default_factory=list)
    passing_threshold: int = 70
    extra_prompt: str = ""
