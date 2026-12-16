"""ProfileAgent：结构化简历 + 标签白名单 → 画像数据。"""

import json

from app.agent.base import ollama_chain, run_agent
from app.agent.prompts import PROFILE_PROMPT
from app.agent.rule_profile import rule_profile
from app.schemas.profile import RADAR_DIMENSIONS, ProfileData


class ProfileAgent:
    """结构化简历 + 标签白名单 → 画像数据的 Agent。

    与 ResumeExtractAgent 的双重保险类似：
    - _sanitize：AI 输出后的标签白名单校验 + 雷达维度补齐（双保险第一道）
    - _merge_with_base：全 50 雷达分或全空字段时用启发式基线替换（双保险第二道）
    """

    def __init__(self):
        self.chain = ollama_chain(PROFILE_PROMPT, ProfileData)

    def run(self, fields: dict, tag_names: list[str], ref_id: int | None = None) -> ProfileData:
        # 提示词 payload 含三个关键上下文：
        # tags=标签白名单 → 强制模型只能从受控词表选，防止编造标签
        # dims=6 个雷达维度 → 强制 abilities 覆盖全部维度，防止模型漏项
        # fields=结构化简历 → JSON 字符串截断 4000 字防提示词过长
        payload = {
            "tags": "、".join(tag_names),
            "dims": "、".join(RADAR_DIMENSIONS),
            "fields": json.dumps(fields, ensure_ascii=False)[:4000],
        }
        out = run_agent("profile_gen", self.chain, payload,
                        rule_fn=lambda: rule_profile(fields, tag_names),
                        ref_type="profile", ref_id=ref_id)
        data = self._sanitize(ProfileData.model_validate(out), tag_names)
        return self._merge_with_base(data, fields, tag_names)

    @staticmethod
    def _merge_with_base(data: ProfileData, fields: dict, whitelist: list[str]) -> ProfileData:
        """规则基线兜底：模型漏填/全默认时，用启发式结果补上，保证画像有信息量。"""
        base = rule_profile(fields, whitelist)
        if not data.profile_title:
            data.profile_title = base.profile_title
        if not data.summary:
            data.summary = base.summary
        if not data.strengths:
            data.strengths = base.strengths
        if not data.weaknesses:
            data.weaknesses = base.weaknesses
        if not data.recommendation:
            data.recommendation = base.recommendation
        # 模型没给任何有效维度分（全默认 50）时采用规则分
        if set(data.abilities.values()) == {50}:
            data.abilities = base.abilities
        if data.tag_names == ["待观察"]:
            data.tag_names = base.tag_names
        return data

    @staticmethod
    def _sanitize(data: ProfileData, whitelist: list[str]) -> ProfileData:
        """标签白名单校验 + 雷达维度补齐（双保险的第二道）。"""
        ws = set(whitelist)
        data.tag_names = [t for t in data.tag_names if t in ws][:8] or ["待观察"]
        full = dict.fromkeys(RADAR_DIMENSIONS, 50)
        for k, v in (data.abilities or {}).items():
            if k in full:
                full[k] = max(0, min(100, int(v)))
        data.abilities = full
        return data
