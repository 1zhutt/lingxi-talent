"""AI 生成类 DTO：JD、邀约等。"""

from pydantic import BaseModel, Field


class JobDesc(BaseModel):
    """AI 反向生成的结构化 JD。"""

    position: str = ""
    department: str = ""
    overview: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)
    preferred: list[str] = Field(default_factory=list)
    growth: str = ""


class InviteLetter(BaseModel):
    """AI 生成的个性化邀约。"""

    subject: str = ""
    greeting: str = ""
    highlights: list[str] = Field(default_factory=list)
    next_steps: str = ""
    signature: str = ""


class JobDescReq(BaseModel):
    """JD 生成请求（可选传入已有硬条件与权重，供 AI 参考）。"""

    job_name: str = ""
    extra_context: str = ""


class InviteReq(BaseModel):
    """邀约生成请求（候选人画像字段由后端组装，前端只传候选人+岗位 id）。"""

    pass
