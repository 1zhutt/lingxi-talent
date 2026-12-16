"""JD 反向生成 Agent：岗位名 + 补充要求 → 结构化 JD。"""

from app.agent.base import ollama_chain, run_agent
from app.agent.prompts import JD_PROMPT
from app.schemas.ai_gen import JobDesc


def rule_job_desc(job_name: str, extra: str = "") -> JobDesc:
    """规则降级 JD：基于岗位名做模板化填充。"""
    extras = extra.strip()
    if extras:
        overview = f"{job_name}岗位，关注 {extras[:40]} 方向。"
    else:
        overview = f"{job_name}岗位，负责相关业务的研发与落地。"

    return JobDesc(
        position=job_name,
        department="技术部",
        overview=overview,
        responsibilities=[
            f"负责 {job_name} 相关模块的设计与开发",
            "参与技术方案评审与选型",
            "推动代码质量与工程化建设",
            "与产品/测试团队协作交付需求",
        ],
        requirements=[
            "本科及以上学历，计算机相关专业",
            "3 年以上相关工作经验",
            "熟悉常用技术栈与开发框架",
            "良好的沟通协作与学习能力",
        ],
        preferred=[
            "有分布式系统或大规模项目经验者优先",
            "有开源贡献或技术博客者优先",
        ],
        growth="团队技术氛围浓厚，有明确的职级与成长路径。",
    )


class JobDescAgent:
    def __init__(self):
        self.chain = ollama_chain(JD_PROMPT, JobDesc)

    def run(self, job_name: str, extra: str = "", ref_id: int | None = None) -> JobDesc:
        job = run_agent(
            "jd_generate",
            self.chain,
            {"job_name": job_name, "extra": extra or "无"},
            rule_fn=lambda: rule_job_desc(job_name, extra),
            ref_type="job",
            ref_id=ref_id,
        )
        if isinstance(job, JobDesc):
            return job
        # 规则降级场景下 rule_fn 已返回 JobDesc，这里是兜底
        return rule_job_desc(job_name, extra)
