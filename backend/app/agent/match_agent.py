"""MatchScoreAgent：岗位 + 候选人 → 软性分与理由。"""

from app.agent.base import ollama_chain, run_agent
from app.agent.prompts import SCORE_PROMPT
from app.agent.rule_profile import rule_soft_score
from app.schemas.match import SoftScore


class MatchScoreAgent:
    """对岗位「非规则维度」（如项目质量、文化匹配）让模型给出 0-100 软性分。

    模型不可用或两次调用均失败时，由 rule_profile.rule_soft_score 兜底，
    因此批量匹配在纯规则模式下也能跑完。
    """

    def __init__(self):
        self.chain = ollama_chain(SCORE_PROMPT, SoftScore)

    def run(self, job_name: str, extra: str, soft_dims: str,
            candidate_text: str, ref_id: int | None = None) -> SoftScore:
        payload = {"job_name": job_name, "extra": extra or "无",
                   "soft_dims": soft_dims, "candidate": candidate_text[:2500]}
        out = run_agent("soft_score", self.chain, payload,
                        rule_fn=lambda: rule_soft_score(extra or "", candidate_text),
                        ref_type="profile", ref_id=ref_id)
        s = SoftScore.model_validate(out)
        s.score = max(0, min(100, int(s.score)))
        return s
