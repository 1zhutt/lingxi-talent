"""雷达解读测试（rule 模式）：规则模板、Agent 降级、服务层组装与边界。"""

import pytest

import app.agent.interpret_agent as interpret_mod
from app.agent.interpret_agent import InterpretAgent, _sorted_dims, rule_interpret
from app.exceptions.errors import BizError
from app.models.profile import TalentProfile
from app.models.resume import ParsedResume, ResumeFile
from app.schemas.profile import RADAR_DIMENSIONS, Interpretation
from app.services import profile_service

ABILITIES_A = {"技术深度": 90, "工程实践": 85, "沟通协作": 70,
               "学习潜力": 88, "业务理解": 60, "领导力": 55}
ABILITIES_B = {"技术深度": 70, "工程实践": 95, "沟通协作": 92,
               "学习潜力": 65, "业务理解": 80, "领导力": 40}


def _candidate(name="陈宇", abilities=None, index=None):
    return {"name": name, "index": index, "abilities": abilities or {}}


# ---- 规则模板 ----

def test_rule_interpret_single():
    """单人：3 条优势 / 2 条短板与追问 / 对比文案为空。"""
    out = rule_interpret([_candidate(index=78.8, abilities=ABILITIES_A)])
    assert "陈宇" in out["overview"] and "78.8" in out["overview"]
    assert len(out["highlights"]) == 3
    assert len(out["gaps"]) == 2
    assert len(out["interview_focus"]) == 2
    assert out["comparison"] == ""
    # 优势按分数降序，技术深度 90 排第一
    assert out["highlights"][0].startswith("技术深度")
    # 短板取最低两维：领导力 55、业务理解 60
    assert any("领导力" in g for g in out["gaps"])
    assert any("业务理解" in g for g in out["gaps"])


def test_rule_interpret_multi():
    """多人：逐维度给出领先者、六条优势、非空对比建议。"""
    out = rule_interpret([_candidate("甲", ABILITIES_A, index=78.8),
                          _candidate("乙", ABILITIES_B, index=75.2)])
    assert len(out["highlights"]) == len(RADAR_DIMENSIONS) == 6
    assert "技术深度：甲 领先（90 分）" in out["highlights"]
    assert "工程实践：乙 领先（95 分）" in out["highlights"]
    assert out["comparison"]
    # 综合指数更高者出现在整体概述里
    assert "甲" in out["overview"] and "78.8" in out["overview"]


def test_rule_interpret_empty():
    """空列表：返回可展示的兜底文案而不是抛异常。"""
    out = rule_interpret([])
    assert "暂无" in out["overview"]
    assert out["highlights"] == []
    assert out["gaps"] == []
    assert out["interview_focus"] == []
    assert out["comparison"] == ""


def test_sorted_dims_tolerates_bad_values():
    """缺失/None/非数字分值按 0 处理，不崩溃且仍按六维降序输出。"""
    dims = _sorted_dims({"技术深度": "88", "工程实践": None,
                         "沟通协作": "abc", "领导力": 70})
    values = dict(dims)
    assert len(dims) == 6
    assert values["技术深度"] == 88
    assert values["工程实践"] == 0
    assert values["沟通协作"] == 0
    assert values["领导力"] == 70
    assert [v for _, v in dims] == sorted([v for _, v in dims], reverse=True)


# ---- InterpretAgent ----

def test_agent_run_uses_rule_fallback(monkeypatch):
    """rule 模式：chain 为 None，run_agent 回落 rule_fn，并把元信息透传。"""
    calls = {}

    def fake_run_agent(purpose, chain, payload, rule_fn,
                       ref_type=None, ref_id=None):
        calls.update(purpose=purpose, chain=chain, payload=payload,
                     ref_type=ref_type, ref_id=ref_id)
        return rule_fn()

    monkeypatch.setattr(interpret_mod, "run_agent", fake_run_agent)
    agent = InterpretAgent()
    result = agent.run([_candidate(abilities=ABILITIES_A)], ref_id=7)

    assert isinstance(result, Interpretation)
    assert result.highlights and result.comparison == ""
    assert calls["purpose"] == "profile_interpret"
    assert calls["chain"] is None
    assert calls["ref_type"] == "profile" and calls["ref_id"] == 7
    assert "candidates" in calls["payload"]


def test_agent_payload_truncated(monkeypatch):
    """超长候选人数据截断到 6000 字，避免本地模型上下文溢出。"""
    captured = {}

    def fake_run_agent(purpose, chain, payload, rule_fn,
                       ref_type=None, ref_id=None):
        captured.update(payload)
        return rule_fn()

    monkeypatch.setattr(interpret_mod, "run_agent", fake_run_agent)
    long_candidate = _candidate(abilities=ABILITIES_A)
    long_candidate["summary"] = "长" * 10000
    InterpretAgent().run([long_candidate])

    assert len(captured["candidates"]) == 6000


# ---- 服务层 ----

class _FakeAgent:
    """记录入参并复用规则模板，避免测试写真实 LLM 日志。"""

    def __init__(self):
        self.calls = []

    def run(self, candidates, ref_id=None):
        self.calls.append({"candidates": candidates, "ref_id": ref_id})
        return Interpretation.model_validate(rule_interpret(candidates))


def _profile(db, name, abilities, summary="", strengths=None, weaknesses=None,
             skills=None, years=6, education="硕士", status="active"):
    r = ResumeFile(filename=f"{name}.txt", stored_path=f"uploads/{name}",
                   status="completed")
    db.add(r)
    db.flush()
    parsed = ParsedResume(resume_id=r.id, name=name, education=education,
                          years_experience=years, skills=skills or ["Python"],
                          raw_json={})
    db.add(parsed)
    db.flush()
    p = TalentProfile(parsed_resume_id=parsed.id, candidate_name=name,
                      summary=summary, strengths=strengths or [],
                      weaknesses=weaknesses or [], abilities=abilities,
                      status=status)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_interpret_profiles_single(db, monkeypatch):
    """单人：候选人字段完整组装，综合指数按权重合成。"""
    p = _profile(db, "陈宇", ABILITIES_A, summary="后端工程师",
                 strengths=["RAG"], weaknesses=["团队管理"],
                 skills=["Python", "RAG"])
    fake = _FakeAgent()
    monkeypatch.setattr(profile_service, "get_interpret_agent", lambda: fake)

    out = profile_service.interpret_profiles(db, [p.id])

    assert out["profile_ids"] == [p.id]
    assert out["comparison"] == ""
    assert len(out["highlights"]) == 3
    cand = fake.calls[0]["candidates"][0]
    assert cand["name"] == "陈宇"
    assert cand["index"] == 78.8  # 90*.3+85*.25+70*.1+88*.1+60*.2+55*.05
    assert cand["abilities"] == ABILITIES_A
    assert cand["skills"] == ["Python", "RAG"]
    assert cand["years_experience"] == 6
    assert cand["education"] == "硕士"
    assert cand["strengths"] == ["RAG"]
    assert cand["weaknesses"] == ["团队管理"]
    assert fake.calls[0]["ref_id"] == p.id


def test_interpret_profiles_compare(db, monkeypatch):
    """多人：候选人按入参顺序传入，输出对比结论与六条优势。"""
    a = _profile(db, "甲", ABILITIES_A)
    b = _profile(db, "乙", ABILITIES_B)
    fake = _FakeAgent()
    monkeypatch.setattr(profile_service, "get_interpret_agent", lambda: fake)

    out = profile_service.interpret_profiles(db, [a.id, b.id])

    assert out["profile_ids"] == [a.id, b.id]
    assert len(out["highlights"]) == 6
    assert out["comparison"]
    names = [c["name"] for c in fake.calls[0]["candidates"]]
    assert names == ["甲", "乙"]


def test_interpret_profiles_rejects_empty(db):
    """空选择：400 业务异常。"""
    with pytest.raises(BizError) as exc:
        profile_service.interpret_profiles(db, [])
    assert exc.value.code == 400


def test_interpret_profiles_not_found(db, monkeypatch):
    """全部 id 不存在：404。"""
    monkeypatch.setattr(profile_service, "get_interpret_agent",
                        lambda: pytest.fail("不应构造解读 Agent"))
    with pytest.raises(BizError) as exc:
        profile_service.interpret_profiles(db, [9999])
    assert exc.value.code == 404


def test_interpret_profiles_ignores_deleted(db, monkeypatch):
    """已删除画像不参与解读。"""
    p = _profile(db, "已删除", ABILITIES_A, status="deleted")
    monkeypatch.setattr(profile_service, "get_interpret_agent",
                        lambda: pytest.fail("不应构造解读 Agent"))
    with pytest.raises(BizError) as exc:
        profile_service.interpret_profiles(db, [p.id])
    assert exc.value.code == 404


def test_interpret_profiles_skips_missing_ids(db, monkeypatch):
    """混合入参：跳过不存在的 id，只解读有效画像。"""
    p = _profile(db, "陈宇", ABILITIES_A)
    fake = _FakeAgent()
    monkeypatch.setattr(profile_service, "get_interpret_agent", lambda: fake)

    out = profile_service.interpret_profiles(db, [9999, p.id])

    assert out["profile_ids"] == [p.id]
    assert len(fake.calls[0]["candidates"]) == 1


def test_interpret_profiles_limits_to_four(db, monkeypatch):
    """最多 4 人参与对比。"""
    profiles = [_profile(db, f"候选{i}", ABILITIES_A) for i in range(5)]
    fake = _FakeAgent()
    monkeypatch.setattr(profile_service, "get_interpret_agent", lambda: fake)

    out = profile_service.interpret_profiles(db, [p.id for p in profiles])

    assert out["profile_ids"] == [p.id for p in profiles[:4]]
    assert len(fake.calls[0]["candidates"]) == 4


def test_interpret_profiles_truncates_long_fields(db, monkeypatch):
    """摘要截断 300 字，优势/短板取前 5 条，技能取前 12 条。"""
    p = _profile(db, "截断", ABILITIES_A, summary="长" * 500,
                 strengths=[f"s{i}" for i in range(10)],
                 weaknesses=[f"w{i}" for i in range(10)],
                 skills=[f"k{i}" for i in range(20)])
    fake = _FakeAgent()
    monkeypatch.setattr(profile_service, "get_interpret_agent", lambda: fake)

    profile_service.interpret_profiles(db, [p.id])

    cand = fake.calls[0]["candidates"][0]
    assert len(cand["summary"]) == 300
    assert len(cand["strengths"]) == 5
    assert len(cand["weaknesses"]) == 5
    assert len(cand["skills"]) == 12
