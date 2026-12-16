"""三套 ChatPromptTemplate 集中管理。"""

from langchain_core.prompts import ChatPromptTemplate

# 六维能力权重：提示词 rubric 与后端 ability_index 共用同一份，避免改一边导致漂移
ABILITY_WEIGHTS = {
    "技术深度": 0.30,
    "工程实践": 0.25,
    "业务理解": 0.20,
    "沟通协作": 0.10,
    "学习潜力": 0.10,
    "领导力": 0.05,
}

# 每个维度的评分说明文字，权重从 ABILITY_WEIGHTS 注入，保证两处永不漂移
_DIM_RUBRIC = [
    ("技术深度", "技能覆盖广度与核心技术掌握程度；0-30 入门、40-60 熟练、70-85 资深、90+ 专家。"),
    ("工程实践", "项目复杂度、生产环境落地、性能/稳定性/工程化经验。"),
    ("业务理解", "行业与业务场景理解、需求转化为方案的能力。"),
    ("沟通协作", "跨团队协作、文档表达、推动落地的能力。"),
    ("学习潜力", "技术迁移速度、成长轨迹、自我驱动。"),
    ("领导力", "带人、主导项目、技术决策影响力。"),
]


def _build_rubric() -> str:
    lines = []
    for dim, desc in _DIM_RUBRIC:
        w = int(ABILITY_WEIGHTS.get(dim, 0) * 100)
        lines.append(f"- {dim}（权重 {w}%）：{desc}")
    return "\n".join(lines)


RESUME_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "你是简历解析助手。必须输出包含全部字段的 JSON，逐字段从简历原文中查找并填写，"
     "确实找不到才留空，禁止编造。字段要求："
     "name（必填，从原文照抄，如 孙晓雯）、phone、email、gender、age、"
     "education（只能是 大专/本科/硕士/博士 之一）、major、"
     "skills（技能名数组）、years_experience（整数）、strengths（一段话）。"),
    ("human", "简历全文：\n{resume}"),
])
# 设计说明：RESUME_PROMPT 给 model 的指令明确"找不到才留空+禁止编造"，
# 但实际跑下来 qwen2.5 偶尔还是会漏填 name 这类太基础的字段——
# 所以 ResumeExtractAgent._backfill 用 regex 二次兜底，两套来源互补

PROFILE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "你是人才评估专家。基于候选人结构化信息生成人才画像。"
     "tag_names 必须且只能从给定标签白名单中选择 3-8 个；"
     "abilities 必须包含全部 6 个维度且每项为 0-100 整数；"
     "strengths/weaknesses 各 2-5 条短句；只依据给定信息，不编造事实。\n"
     "六维评分口径（按证据打分，同一份数据应给出稳定结果；证据不足取 50-60 中间值，不要因缺失直接给 0）：\n"
     f"{_build_rubric()}\n"
     "权重只表示维度重要度，不要用它加权相加，六维各自独立给分。"),
    ("human",
     "标签白名单：{tags}\n能力维度：{dims}\n候选人信息：{fields}"),
])
# 设计说明：PROFILE_PROMPT 要求 tag_names 只能从白名单选，
# 但模型仍可能偶尔"创造"白名单外的标签——所以 ProfileAgent._sanitize 做二次白名单过滤，
# 这就是"提示词约束 + 代码校验"双保险

SCORE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "你是岗位匹配评估专家。只评估候选人的软性维度（项目质量、潜力、与补充要求的契合度），"
     "输出 0-100 的整数 score 和一句话 reason。硬性条件由系统判定，你不需要重复判断。"),
    ("human",
     "岗位：{job_name}\n补充要求：{extra}\n评分维度说明：{soft_dims}\n"
     "候选人：{candidate}"),
])
# 设计说明：SCORE_PROMPT 只让模型评"软性"维度，硬条件（学历/年限/必选技能）和可量化维度（技能重合率）
# 全部由 match_service 的纯代码流水线计算，保证整条匹配链路可解释

INTERPRET_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "你是资深人才评估顾问。根据候选人的六维能力分数（0-100）与背景摘要，输出结构化解读。"
     "overview 用 2-3 句概括整体能力结构，点出最突出与最薄弱的维度；"
     "highlights 给 2-4 条优势，必须带维度名和分数；"
     "gaps 给 1-3 条短板或数据不足的维度；"
     "interview_focus 给 2-4 条可执行的面试追问方向；"
     "只有一位候选人时 comparison 置空，多位候选人时用 2-3 句对比差异并给出选择建议。"
     "只依据给定数据，不编造经历。"),
    ("human", "候选人数据（JSON）：{candidates}"),
])

JD_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "你是资深 HR，根据输入的岗位名和补充要求，输出一份可直接发布的结构化 JD。"
     "position 为职位标题；department 为推荐部门；"
     "responsibilities 给 4-6 条职责描述（动宾结构，每条一句话）；"
     "requirements 给 4-6 条必备条件（学历/年限/技能/能力等）；"
     "preferred 给 2-4 条加分项；growth 用 1-2 句描述团队文化与成长路径；"
     "overview 用一句话概括这个岗位。"
     "语言风格：专业但不生硬，避免堆砌黑话。"),
    ("human", "岗位：{job_name}\n补充要求：{extra}"),
])

INVITE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "你是招聘专员，要给匹配通过的候选人写一份邀约。"
     "subject 为邮件/IM 主题；greeting 用一句话打招呼并自我介绍；"
     "highlights 给 2-3 条与该候选人画像强相关的吸引点（比如他的某项技能/经验正好匹配岗位亮点）；"
     "next_steps 用 2-3 句说清下一步（约面方式、时间可选范围）；"
     "signature 用一句礼貌结尾。"
     "语气热情但专业，不要过度承诺。"),
    ("human", "岗位：{job_name}\n候选人画像：{profile}\n补充要求：{extra}"),
])
# 设计说明：解读只基于画像已有分数与摘要，不重新打分，避免同一份数据出现两套结论

ASSESSMENT_JUDGE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "你是人才测评阅卷专家。请根据题目、参考答案要点和候选人回答，给出 0-100 的整数分数和简短理由。"
     "评分标准：完全切中要点且有深度 85-100；基本切中要点 60-84；部分相关 40-59；明显跑题 0-39。"
     "只输出 JSON：{\"score\": 整数, \"reason\": \"一句话理由\"}。"),
    ("human",
     "题目：{question}\n参考答案要点：{reference}\n候选人回答：{answer}"),
])
# 设计说明：主观题没有标准答案，用 LLM-as-Judge 按要点给分；
# 若 LLM 不可用，assessment_service 里有基于关键词命中的规则兜底（保证功能不挂）
