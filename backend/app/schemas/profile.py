"""人才画像 DTO：六维能力定义与画像 Agent 结构化输出。"""

from pydantic import BaseModel, Field

# 雷达图固定六维，画像 Agent 必须按这六个键输出 0-100 分
RADAR_DIMENSIONS = ["技术深度", "工程实践", "沟通协作", "学习潜力", "业务理解", "领导力"]


class ProfileData(BaseModel):
    """画像 Agent 的结构化输出（LangChain with_structured_output 绑定）。"""

    profile_title: str = ""                                  # 一句话画像标题
    summary: str = ""                                        # 综合评语
    strengths: list[str] = Field(default_factory=list)       # 优势
    weaknesses: list[str] = Field(default_factory=list)      # 待提升项
    abilities: dict[str, int] = Field(default_factory=dict)  # {维度: 0-100}
    tag_names: list[str] = Field(default_factory=list)       # 只能从受控标签库选
    recommendation: str = ""                                 # 用人建议


class Interpretation(BaseModel):
    """六维能力雷达解读 Agent 的结构化输出。"""

    overview: str = ""                                   # 整体能力结构概括
    highlights: list[str] = Field(default_factory=list)  # 优势维度
    gaps: list[str] = Field(default_factory=list)        # 短板/数据不足
    interview_focus: list[str] = Field(default_factory=list)  # 面试追问方向
    comparison: str = ""                                 # 多人对比时的差异与建议
