"""ResumeExtractAgent：简历全文 → ResumeFields。Service 层只依赖本类。"""

from app.agent.base import ollama_chain, run_agent
from app.agent.prompts import RESUME_PROMPT
from app.agent.rule_impl import extract_resume_fields
from app.schemas.resume import ResumeFields

MAX_CHARS = 8000


class ResumeExtractAgent:
    """简历全文 → 结构化 ResumeFields 的 Agent。

    链路：resume text[:8000] → ResumeExtractAgent.run → run_agent("resume_extract")
    → ollama 成功用 ChatOllama.with_structured_output，失败回落 extract_resume_fields
    → _backfill 规则兜底漏填字段（姓名/电话/邮箱/学历/年限）
    """

    def __init__(self):
        self.chain = ollama_chain(RESUME_PROMPT, ResumeFields)

    def run(self, text: str, ref_id: int | None = None) -> ResumeFields:
        payload = {"resume": text[:MAX_CHARS]}
        out = run_agent("resume_extract", self.chain, payload,
                        rule_fn=lambda: extract_resume_fields(text),
                        ref_type="resume", ref_id=ref_id)
        fields = ResumeFields.model_validate(out)
        return self._backfill(fields, text)

    @staticmethod
    def _backfill(fields: ResumeFields, text: str) -> ResumeFields:
        """模型漏填的确定性字段用规则抽取回填兜底。

        设计决策：即使模型成功也可能漏填 name/phone/email 这些"太简单不值得模型输出"的字段，
        此时用 rule_impl.extract_resume_fields 的 regex 结果补上。这是保险——两个来源互补。
        """
        if all([fields.name, fields.phone, fields.email, fields.education,
                fields.years_experience]):
            return fields
        base = extract_resume_fields(text)
        for k in ("name", "phone", "email", "gender", "age", "education",
                  "major", "years_experience"):
            if not getattr(fields, k) and getattr(base, k):
                setattr(fields, k, getattr(base, k))
        if not fields.skills:
            fields.skills = base.skills
        if not fields.strengths:
            fields.strengths = base.strengths
        return fields
