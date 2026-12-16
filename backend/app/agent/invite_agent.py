"""智能邀约 Agent：候选人画像 + 岗位 → 个性化邀约话术。"""

from app.agent.base import ollama_chain, run_agent
from app.agent.prompts import INVITE_PROMPT
from app.schemas.ai_gen import InviteLetter


def rule_invite(job_name: str, candidate_name: str, extra: str = "") -> InviteLetter:
    """规则降级邀约：模板化填充。"""
    highlights = [
        f"您在简历中展示的背景与 {job_name} 岗位高度契合",
    ]
    if extra.strip():
        highlights.append(f"我们特别关注您在 {extra.strip()[:20]} 方向的经验")

    return InviteLetter(
        subject=f"邀约：{job_name} 岗位面试邀请",
        greeting=f"您好 {candidate_name}，我是灵犀人才招聘团队，",
        highlights=highlights,
        next_steps="若您对这个机会感兴趣，请回复邮件，我们将尽快与您确认面试时间（周一至周五 10:00-18:00 均可安排）。",
        signature="期待您的回复！",
    )


class InviteAgent:
    def __init__(self):
        self.chain = ollama_chain(INVITE_PROMPT, InviteLetter)

    def run(self, job_name: str, profile: dict, extra: str = "", ref_id: int | None = None) -> InviteLetter:
        name = profile.get("candidate_name") or profile.get("name") or "候选人"
        payload = {"job_name": job_name, "profile": str(profile)[:3000], "extra": extra or "无"}
        letter = run_agent(
            "invite_generate",
            self.chain,
            payload,
            rule_fn=lambda: rule_invite(job_name, name, extra),
            ref_type="match_result",
            ref_id=ref_id,
        )
        if isinstance(letter, InviteLetter):
            return letter
        return rule_invite(job_name, name, extra)
