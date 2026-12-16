"""Agent 层 rule 降级实现：正则 + 词典 + 启发式。

注意：这是真实的降级算法（可运行、可评测），不是写死的 mock 数据。
它同时被包装为 LangChain Runnable（见 rule_model.py），与 ChatOllama 同接口可切换。
"""

import re

from app.schemas.resume import ResumeFields

PHONE_RE = re.compile(r"(1[3-9]\d{9})")          # 大陆手机号
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")  # 标准邮箱
# 姓名：优先匹配显式标签（"姓名: 孙晓雯" / "Name: David Lin"），英文名最多 3 个单词
NAME_RE = re.compile(
    r"(?:姓\s*名|Name|Full Name|Candidate Name)\s*[:：]?\s*"
    r"([\u4e00-\u9fa5· \t\u3000]{2,20}|[A-Za-z][A-Za-z.'-]*([ \t]+[A-Za-z][A-Za-z.'-]*){0,2})",
    re.I,
)
# 英文姓名清洗黑名单：出现这些词说明捕获串已经越界到简历标题/职位/其他字段标签
EN_NAME_BLOCK = {
    # 简历标题与常见栏目
    "RESUME", "CURRICULUM", "VITAE", "PROFILE", "SUMMARY", "OBJECTIVE",
    "EXPERIENCE", "EDUCATION", "SKILLS", "PROJECT", "PROJECTS", "CONTACT",
    "PERSONAL", "INFORMATION", "WORK", "HISTORY", "REFERENCE", "REFERENCES",
    # 其他字段标签
    "NAME", "GENDER", "AGE", "EMAIL", "PHONE", "MOBILE", "TEL", "ADDRESS",
    # 常见职位词（防止把首行 "Senior Software Engineer" 误判为姓名）
    "SENIOR", "JUNIOR", "SOFTWARE", "ENGINEER", "DEVELOPER", "MANAGER",
    "ANALYST", "CONSULTANT", "SPECIALIST", "INTERN", "DESIGNER", "ARCHITECT",
    "SCIENTIST", "RESEARCHER", "LEAD", "DIRECTOR", "OFFICER", "ASSISTANT",
    "COORDINATOR", "PROFESSIONAL", "EXPERT",
}
# 英文称谓：出现在姓名前但本身不属于姓名（"Mr. David Lin" → "David Lin"）
EN_NAME_HONORIFICS = {"MR", "MRS", "MS", "MISS", "DR", "PROF", "SIR", "MADAM"}
# 中文姓名黑名单：这些短行是简历栏目名，不是姓名
CN_NAME_BLOCK = {
    "个人简历", "求职简历", "简历", "个人简介", "个人资料", "个人信息",
    "基本信息", "联系方式", "工作经历", "工作经验", "教育背景",
    "教育经历", "项目经验", "项目经历", "专业技能", "技能特长", "自我评价",
    "个人优势", "求职意向", "兴趣爱好", "荣誉奖项", "培训经历", "语言能力",
}
# 中文首行兜底的栏目停止词：行内出现这些词说明是简历栏目而不是姓名
CN_LINE_STOP_WORDS = (
    "简历", "信息", "资料", "经历", "经验", "背景", "技能", "评价", "优势",
    "意向", "兴趣", "荣誉", "奖项", "培训", "能力", "城市", "期望", "工作",
    "教育", "项目", "专业", "学历", "联系方式", "姓名",
)
# 中文姓名清洗时的字段停止词：同行出现这些词说明姓名已经结束，需要立即截断
CN_FIELD_STOP_RE = re.compile(
    r"性别|年龄|电话|手机|邮箱|学历|专业|民族|籍贯|住址|地址|求职|政治面貌|工作经验"
)
AGE_RE = re.compile(r"年\s*龄[:：]?\s*(\d{2,3})|(\d{2,3})\s*岁")   # "年龄: 25" 或 "25岁"
YEARS_RE = re.compile(r"(\d{1,2})\s*年(?:以上)?(?:工作|经验|从业)?")  # "5年工作经验"
GENDER_RE = re.compile(r"性\s*别[:：]?\s*(男|女)")
MAJOR_RE = re.compile(r"专\s*业[:：]?\s*([\u4e00-\u9fa5A-Za-z（）()/]{2,20})")  # "专业: 计算机科学"

# 学历正则按博士→大专优先级匹配（避免硕士被"本科"先命中）
EDUCATION_PATTERNS = [
    ("博士", r"博士|Ph\.?D"),
    ("硕士", r"硕士|研究生"),
    ("本科", r"本科|学士|大学.*本科"),
    ("大专", r"大专|专科|高职"),
]

# 技能词典：实际项目中可以从各行业 SDK 文档、GitHub trending 等扩展
# 规则：text.lower() 里命中 skill.lower() 就计入，简单有效
SKILL_DICT = [
    "Python", "Java", "Go", "C++", "JavaScript", "TypeScript", "SQL", "MySQL", "Redis",
    "PyTorch", "TensorFlow", "Pandas", "NumPy", "Scikit", "Spark", "Hadoop", "Hive",
    "Flink", "Kafka", "Docker", "Kubernetes", "K8s", "Linux", "Git", "React", "Vue",
    "Spring", "FastAPI", "Django", "Flask", "LangChain", "RAG", "NLP", "CV",
    "大模型", "LLM", "机器学习", "深度学习", "数据分析", "数据挖掘", "ETL",
    "Excel", "Tableau", "PowerBI", "算法", "推荐系统", "搜索", "微服务", "分布式",
]

# 别名映射：统一命名，"k8s" → "Kubernetes"，"langchain" → "LangChain" 等
SKILL_ALIASES = {"k8s": "Kubernetes", "langchain": "LangChain", "rag": "RAG", "nlp": "NLP",
                 "cv": "CV", "llm": "LLM", "大模型": "大模型"}

# 优势/自我评价部分标题关键词
STRENGTH_HEADS = re.compile(r"(个人优势|自我评价|个人总结|优势|Summary)")


def _clean_en_name(candidate: str, *, allow_lowercase: bool = False) -> str:
    """清洗英文姓名候选串。

    正则捕获时容易把同一行后面的字段一起吃掉（如 "David Lin    Gender: Male"），
    这里逐词扫描：跳过 Mr./Dr. 等称谓，遇到黑名单词/非法字符立即停止，
    最终只接受 2~3 个英文单词作为姓名。

    大小写策略：默认要求首字母大写（兼容 DAVID LIN）；
    只有带明确 "Name:" 标签时才允许全小写（allow_lowercase=True），
    因为无标签的首行全小写很容易把 "machine learning" 这类职位/技术词误判成姓名。

    Args:
        candidate: 正则捕获的原始候选串
        allow_lowercase: 是否允许全小写姓名（仅"Name:"标签场景开启）
    Returns:
        清洗后的英文姓名；不符合姓名特征时返回空字符串
    """
    parts: list[str] = []
    for word in candidate.replace(",", " ").split():
        token = word.strip(".:-")
        if not token:
            continue
        upper = token.upper()
        # 称谓不是姓名的一部分，跳过但继续往后读（如 "Mr. David Lin"）
        if upper in EN_NAME_HONORIFICS:
            continue
        # 命中简历标题/职位/字段标签 → 说明已经越界，截断
        if upper in EN_NAME_BLOCK:
            break
        # 只保留纯英文字母（允许 . ' -），含数字或中文则截断
        if not re.fullmatch(r"[A-Za-z][A-Za-z.'-]*", token):
            break
        # 首行兜底时要求首字母大写（兼容全大写写法 DAVID LIN）
        if not allow_lowercase and not token[0].isupper():
            break
        parts.append(token)
        if len(parts) >= 3:
            break
    return " ".join(parts) if len(parts) >= 2 else ""


def _clean_cn_name(candidate: str) -> str:
    """清洗"姓名:"标签后的中文姓名候选串。

    中文简历常把姓名和性别/年龄写在同一行（"姓名: 孙晓雯    性别: 女"），
    PDF 提取还可能在姓名中间插入空格（"孙 晓 雯"）。处理顺序：先按字段词截断
    → 去掉所有空白 → 校验，两种情况都能稳定得到 "孙晓雯"。

    长度规则：普通中文姓名 2~6 字；少数民族姓名允许 "·" 且总长放宽到 10 字。

    Args:
        candidate: 正则捕获的候选串
    Returns:
        清洗后的中文姓名；不符合姓名特征时返回空字符串
    """
    text = CN_FIELD_STOP_RE.split(candidate.strip())[0]
    compact = re.sub(r"[ \t\u3000]", "", text)
    if not compact or compact in CN_NAME_BLOCK:
        return ""
    if not re.fullmatch(r"[\u4e00-\u9fa5·]+", compact):
        return ""
    limit = 10 if "·" in compact else 6
    return compact if 2 <= len(compact) <= limit else ""


def _name_from_line(line: str) -> str:
    """判断整行是否是中文姓名（无"姓名"标签时的首行兜底）。

    要求整行去掉空白后是 2~6 个汉字（少数民族姓名含 "·" 放宽到 10），
    并且不含任何栏目词（简历/信息/经历/意向/城市等），避免把
    "个人简历""期望城市北京"这类标题行误判成姓名。

    Args:
        line: 简历中的一行文本
    Returns:
        命中时返回姓名字符串，否则返回空字符串
    """
    compact = re.sub(r"[ \t\u3000]", "", line.strip())
    if not compact or compact in CN_NAME_BLOCK:
        return ""
    if not re.fullmatch(r"[\u4e00-\u9fa5·]+", compact):
        return ""
    limit = 10 if "·" in compact else 6
    if not 2 <= len(compact) <= limit:
        return ""
    # 行内含栏目词 → 是标题而不是姓名
    if any(word in compact for word in CN_LINE_STOP_WORDS):
        return ""
    return compact


def extract_name(text: str) -> str:
    """抽取姓名：先看 "姓名:/Name:" 显式标签，再兜底"首行直接写姓名"的写法。

    设计决策：中文简历普遍带"姓名"标签，但也常见首行直接写 "孙晓雯"；
    英文简历则常见 "David Lin" 甚至标题行 "RESUME"。因此兜底统一扫描前 6 行，
    中文用整行严格匹配 + 栏目名黑名单，英文用逐词清洗 + 标题/职位黑名单，
    二者都命中不到就返回空字符串（不影响后续流程）。

    Args:
        text: 简历全文
    Returns:
        姓名字符串；识别不到时返回空字符串
    """
    matched = NAME_RE.search(text)
    if matched:
        raw = matched.group(1).strip()
        # 中文姓名需要清洗同行粘连的性别/年龄等字段；英文姓名逐词清洗
        if re.search(r"[\u4e00-\u9fa5]", raw):
            return _clean_cn_name(raw)
        # 带 "Name:" 标签时允许全小写姓名（如 "name: david lin"）
        return _clean_en_name(raw, allow_lowercase=True)

    # 无显式标签：逐行兜底，兼容"首行即姓名"的中文与英文简历
    for line in text.splitlines()[:6]:
        cn_name = _name_from_line(line)
        if cn_name:
            return cn_name
        en_name = _clean_en_name(line.strip())
        if en_name:
            return en_name
    return ""


def extract_education(text: str) -> str | None:
    for label, pat in EDUCATION_PATTERNS:
        if re.search(pat, text):
            return label
    return None


def extract_skills(text: str) -> list[str]:
    found: list[str] = []
    low = text.lower()
    for skill in SKILL_DICT:
        if skill.lower() in low:
            norm = SKILL_ALIASES.get(skill.lower(), skill)
            if norm not in found:
                found.append(norm)
    return found


def extract_strengths(text: str) -> str:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if STRENGTH_HEADS.search(line):
            body = " ".join(l.strip() for l in lines[i:i + 6] if l.strip() and not STRENGTH_HEADS.fullmatch(l.strip()))
            return re.sub(STRENGTH_HEADS.pattern + r"[:：]?", "", body, count=1).strip()[:500]
    return ""


def extract_resume_fields(text: str) -> ResumeFields:
    """从简历全文抽取结构化字段（rule 模式核心函数）。"""
    phone = PHONE_RE.search(text)
    email = EMAIL_RE.search(text)
    age = AGE_RE.search(text)
    gender = GENDER_RE.search(text)
    years = YEARS_RE.search(text)
    major = MAJOR_RE.search(text)

    return ResumeFields(
        name=extract_name(text),
        phone=phone.group(1) if phone else None,
        email=email.group(0) if email else None,
        gender=gender.group(1) if gender else None,
        age=int(age.group(1) or age.group(2)) if age else None,
        education=extract_education(text),
        major=major.group(1).strip() if major else None,
        skills=extract_skills(text),
        years_experience=int(years.group(1)) if years else 0,
        strengths=extract_strengths(text),
    )
