"""Ollama 直连验证：不经 HTTP，直接测三个 Agent 与 Embeddings 的真实模型链路。

用法：cd backend && venv/Scripts/python.exe scripts/test_ollama_direct.py
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["AI_MODE"] = "ollama"

from app.agent.match_agent import MatchScoreAgent  # noqa: E402
from app.agent.profile_agent import ProfileAgent  # noqa: E402
from app.agent.resume_agent import ResumeExtractAgent  # noqa: E402
from app.llm_probe import probe_embeddings  # noqa: E402

SAMPLE = """个人简历
姓名: 孙晓雯    性别: 女    年龄: 27
电话: 13800001005    邮箱: sunxw.demo@test.com
学历: 硕士    专业: 金融学
工作年限: 3年
技能: Python SQL 数据分析 Excel 风控建模
个人优势: 金融+数据复合背景，做过评分卡与反欺诈模型，自学过大模型微调。
"""


def main() -> None:
    t0 = time.monotonic()
    f = ResumeExtractAgent().run(SAMPLE)
    print(f"[extract {time.monotonic()-t0:.1f}s]", f.name, f.education, f.years_experience, f.skills)
    assert f.name == "孙晓雯"

    t0 = time.monotonic()
    p = ProfileAgent().run(f.model_dump(), ["Python", "大模型", "高潜", "资深", "风控建模", "跨行业"])
    print(f"[profile {time.monotonic()-t0:.1f}s]", p.profile_title, "|", p.tag_names, "|", p.abilities)

    t0 = time.monotonic()
    s = MatchScoreAgent().run("高级算法工程师", "有大模型微调经验者优先",
                              "项目质量（结合补充要求评估）",
                              f"{f.name}，{f.education}，{f.years_experience}年，技能{f.skills}，{f.strengths}")
    print(f"[soft-score {time.monotonic()-t0:.1f}s]", s.score, s.reason)

    probe_embeddings()
    print("\nOLLAMA DIRECT OK ✅")


if __name__ == "__main__":
    main()
