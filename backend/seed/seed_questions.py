"""智能测评题库种子数据：每个维度 1 道选择 + 1 道主观，共 12 题。

幂等：按题目内容去重，已存在则跳过。
"""

from app.models.assessment import QuestionBank

# (dimension, type, content, options, answer, is_multi, difficulty)
_SEED = [
    # ===== 技术深度 =====
    ("技术深度", "choice",
     "以下哪种数据结构最适合实现 LRU 缓存？",
     [{"key": "A", "text": "数组"}, {"key": "B", "text": "哈希表 + 双向链表"},
      {"key": "C", "text": "栈"}, {"key": "D", "text": "队列"}],
     "B", False, 3),
    ("技术深度", "subjective",
     "请解释什么是向量数据库中的相似度检索，并说明它在 RAG 系统中的作用。",
     None, "向量数据库,相似度检索,余弦相似度,RAG,召回", False, 3),

    # ===== 工程实践 =====
    ("工程实践", "choice",
     "在生产环境中，以下哪项最能提升系统的可观测性？",
     [{"key": "A", "text": "增加日志级别为 DEBUG"}, {"key": "B", "text": "接入分布式追踪与指标监控"},
      {"key": "C", "text": "关闭慢查询日志"}, {"key": "D", "text": "减少接口超时时间"}],
     "B", False, 3),
    ("工程实践", "subjective",
     "当线上服务出现偶发超时，你的排查思路是什么？请列出关键步骤。",
     None, "监控,指标,日志,链路追踪,复现,根因,回滚", False, 3),

    # ===== 业务理解 =====
    ("业务理解", "choice",
     "以下哪项最能体现对业务目标的理解？",
     [{"key": "A", "text": "只关注代码质量"}, {"key": "B", "text": "把需求转化为可衡量的业务指标"},
      {"key": "C", "text": "拒绝所有需求变更"}, {"key": "D", "text": "只做技术调研"}],
     "B", False, 3),
    ("业务理解", "subjective",
     "如果你负责一个招聘平台，你会关注哪些核心业务指标来衡量产品健康度？",
     None, "转化率,留存,时长,匹配率,成本,ROI,北极星指标", False, 3),

    # ===== 沟通协作 =====
    ("沟通协作", "choice",
     "跨团队协作中，以下哪种做法最有效？",
     [{"key": "A", "text": "只在会议上沟通"}, {"key": "B", "text": "书面确认结论并同步干系人"},
      {"key": "C", "text": "各自为战"}, {"key": "D", "text": "只和直属领导沟通"}],
     "B", False, 3),
    ("沟通协作", "subjective",
     "当技术方案与产品需求产生冲突时，你会如何推动达成共识？",
     None, "倾听,需求,方案,权衡,数据,共识,妥协", False, 3),

    # ===== 学习潜力 =====
    ("学习潜力", "choice",
     "面对一个不熟悉的新技术，最高效的学习方式是？",
     [{"key": "A", "text": "只读文档"}, {"key": "B", "text": "边做边学，先跑通最小示例再深入"},
      {"key": "C", "text": "等别人学会再教"}, {"key": "D", "text": "只看源码不实践"}],
     "B", False, 3),
    ("学习潜力", "subjective",
     "请举例说明你如何在短时间内掌握一项新技术并应用到项目中。",
     None, "目标,拆解,实践,复盘,迁移,输出", False, 3),

    # ===== 领导力 =====
    ("领导力", "choice",
     "作为技术负责人，以下哪项最能体现领导力？",
     [{"key": "A", "text": "所有决策自己拍板"}, {"key": "B", "text": "赋能团队成员并推动目标达成"},
      {"key": "C", "text": "只关注自己的代码"}, {"key": "D", "text": "频繁加班压进度"}],
     "B", False, 3),
    ("领导力", "subjective",
     "当团队成员对技术方案产生分歧时，你会如何引导决策？",
     None, "目标,倾听,权衡,决策,共识,责任", False, 3),
]


def seed_questions(db) -> None:
    existing = {q.content for q in db.query(QuestionBank).all()}
    added = 0
    for dim, qtype, content, options, answer, is_multi, diff in _SEED:
        if content in existing:
            continue
        db.add(QuestionBank(dimension=dim, question_type=qtype, content=content,
                            options=options, answer=answer, is_multi=is_multi,
                            difficulty=diff, tags=[]))
        added += 1
    if added:
        db.commit()
        print(f"[seed] questions: +{added}")
