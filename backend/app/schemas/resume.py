"""简历结构化字段 DTO。"""

from typing import Optional

from pydantic import BaseModel, Field


class ResumeFields(BaseModel):
    """简历结构化抽取的目标模型（LangChain with_structured_output 绑定它）。

    所有字段都有默认值，模型漏填时不会校验失败，再由 ResumeExtractAgent._backfill 兜底。
    """

    name: str = ""
    phone: Optional[str] = None
    email: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = None
    education: Optional[str] = None
    major: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    years_experience: int = 0
    strengths: str = ""


# 学历档位顺序，供匹配时比较最低学历
EDUCATION_LEVELS = ["大专", "本科", "硕士", "博士"]
