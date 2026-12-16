from pydantic import BaseModel


class SoftScore(BaseModel):
    """匹配软性评分 Agent 的结构化输出。"""

    score: int = 0      # 0-100
    reason: str = ""
