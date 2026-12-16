"""InterpretAgent：六维能力雷达/多人对比 → 可读解读（LLM + 规则兜底）。"""

import json

from app.agent.base import ollama_chain, run_agent
from app.agent.prompts import INTERPRET_PROMPT
from app.schemas.profile import RADAR_DIMENSIONS, Interpretation


def _sorted_dims(abilities: dict) -> list[tuple[str, int]]:
    """按分数从高到低排序六维，缺失维度按 0 计。"""
    pairs = []
    for dim in RADAR_DIMENSIONS:
        try:
            val = int((abilities or {}).get(dim) or 0)
        except (TypeError, ValueError):
            val = 0
        pairs.append((dim, val))
    return sorted(pairs, key=lambda x: x[1], reverse=True)


def rule_interpret(candidates: list[dict]) -> dict:
    """规则兜底：无 LLM 时按分数高低生成模板化解读，保证功能可用。"""
    if not candidates:
        return {"overview": "暂无足够数据进行能力解读。", "highlights": [],
                "gaps": [], "interview_focus": [], "comparison": ""}

    if len(candidates) == 1:
        c = candidates[0]
        dims = _sorted_dims(c.get("abilities") or {})
        top, low = dims[:3], dims[-2:]
        overview = (
            f"{c.get('name', '候选人')} 综合能力指数 {c.get('index', '—')}，"
            f"最强在{top[0][0]}（{top[0][1]}）与{top[1][0]}（{top[1][1]}），"
            f"相对薄弱的是{low[-1][0]}（{low[-1][1]}）。"
        )
        return {
            "overview": overview,
            "highlights": [f"{d} {v} 分，是当前画像的优势维度" for d, v in top],
            "gaps": [f"{d} {v} 分，建议面试中补充验证" for d, v in low],
            "interview_focus": [f"围绕{d}准备深挖问题，确认真实水平" for d, _ in low],
            "comparison": "",
        }

    leaders = {}
    for dim in RADAR_DIMENSIONS:
        best = max(candidates, key=lambda c: int((c.get("abilities") or {}).get(dim) or 0))
        leaders[dim] = (best.get("name", "候选人"),
                        int((best.get("abilities") or {}).get(dim) or 0))
    names = "、".join(c.get("name", "候选人") for c in candidates)
    best_overall = max(candidates, key=lambda c: c.get("index") or 0)
    return {
        "overview": (f"本次对比 {names}，{best_overall.get('name')} 综合能力指数最高"
                     f"（{best_overall.get('index', '—')}）。"),
        "highlights": [f"{d}：{name} 领先（{score} 分）"
                       for d, (name, score) in leaders.items()],
        "gaps": ["多人对比下短板需结合岗位要求判断，不能只看总分"],
        "interview_focus": ["按岗位最关键维度优先追问领先者的项目证据",
                            "对落后维度设计场景题，验证差距是否可弥补"],
        "comparison": (f"若岗位更看重技术深度与工程实践，优先 {best_overall.get('name')}；"
                       f"其余候选人可在各自领先维度作为备选。"),
    }


class InterpretAgent:
    """把候选人六维能力与背景摘要转成解读文本。"""

    def __init__(self):
        self.chain = ollama_chain(INTERPRET_PROMPT, Interpretation)

    def run(self, candidates: list[dict], ref_id: int | None = None) -> Interpretation:
        # 截断到 6000 字，避免本地小模型上下文过长导致复读
        payload = {"candidates": json.dumps(candidates, ensure_ascii=False)[:6000]}
        out = run_agent("profile_interpret", self.chain, payload,
                        rule_fn=lambda: rule_interpret(candidates),
                        ref_type="profile", ref_id=ref_id)
        return Interpretation.model_validate(out)
