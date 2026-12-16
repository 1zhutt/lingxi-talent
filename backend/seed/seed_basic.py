"""标签与示例岗位种子（main 启动时灌入，幂等）。"""

from sqlalchemy.orm import Session

from app.models.job import JobProfile
from app.models.profile import TalentTag

TAGS = [
    # 技能类
    ("Python", "skill"), ("Java", "skill"), ("Go", "skill"), ("SQL", "skill"),
    ("PyTorch", "skill"), ("TensorFlow", "skill"), ("大模型", "skill"), ("LangChain", "skill"),
    ("RAG", "skill"), ("NLP", "skill"), ("计算机视觉", "skill"), ("机器学习", "skill"),
    ("数据分析", "skill"), ("Spark", "skill"), ("Kubernetes", "skill"), ("Docker", "skill"),
    ("微服务", "skill"), ("React", "skill"), ("前端工程", "skill"), ("分布式", "skill"),
    ("风控建模", "skill"), ("推荐系统", "skill"),
    # 素质类
    ("高潜", "quality"), ("自驱", "quality"), ("沟通协作", "quality"), ("领导力", "quality"),
    ("严谨细致", "quality"), ("抗压", "quality"),
    # 经验类
    ("应届", "experience"), ("1-3年", "experience"), ("3-5年", "experience"),
    ("5年+", "experience"), ("跨行业", "experience"), ("资深", "experience"),
    ("缺管理经验", "experience"), ("待观察", "experience"),
]

JOBS = [
    dict(name="高级算法工程师",
         hard_conditions={"min_education": "本科", "min_years": 5, "required_skills": ["Python"]},
         score_rules=[
             {"dim": "技能匹配", "weight": 40, "desc": "必选技能命中占比，加分技能每个+5"},
             {"dim": "经验深度", "weight": 30, "desc": "年限分档：5-8年满分，3-5年70%"},
             {"dim": "学历背景", "weight": 15, "desc": "博士100/硕士90/本科80/大专60"},
             {"dim": "项目质量", "weight": 15, "desc": "由 AI 结合补充要求评估"}],
         passing_threshold=70,
         extra_prompt="有大规模分布式训练或大模型微调项目经验者优先"),
    dict(name="数据分析师",
         hard_conditions={"min_education": "大专", "min_years": 2, "required_skills": ["SQL"]},
         score_rules=[
             {"dim": "技能匹配", "weight": 50, "desc": "SQL/Excel/BI 等数据技能命中"},
             {"dim": "经验深度", "weight": 25, "desc": "年限分档"},
             {"dim": "学历背景", "weight": 25, "desc": "学历档位"}],
         passing_threshold=60,
         extra_prompt="有电商或金融业务背景优先"),
]


def seed_basic(db: Session) -> None:
    for name, cat in TAGS:
        if not db.query(TalentTag).filter(TalentTag.name == name).first():
            db.add(TalentTag(name=name, category=cat, description=f"{cat} 类标签"))
    for j in JOBS:
        if not db.query(JobProfile).filter(JobProfile.name == j["name"]).first():
            db.add(JobProfile(**j))
    db.commit()
