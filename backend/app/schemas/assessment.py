"""智能测评相关 Pydantic Schema。"""

from typing import Optional

from pydantic import BaseModel


class JudgeResult(BaseModel):
    """主观题 LLM 阅卷输出：分数 + 一句话理由。"""
    score: int
    reason: str = ""


class QuestionIn(BaseModel):
    dimension: str
    question_type: str  # choice / subjective
    content: str
    options: Optional[list] = None
    answer: object = None
    is_multi: bool = False
    difficulty: int = 3
    tags: list = []


class AssessmentSubmit(BaseModel):
    answers: dict  # {question_id: "A" 或 "答案文本"}
