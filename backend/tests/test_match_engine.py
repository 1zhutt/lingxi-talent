"""匹配引擎测试（rule 模式，确定性）：硬过滤 / 规则分 / 合成 / 覆盖更新 / 校验。"""

import pytest

from app.exceptions.errors import BizError
from app.models.job import JobProfile
from app.models.profile import TalentProfile
from app.models.resume import ParsedResume, ParseTask, ResumeFile
from app.schemas.job import JobUpsert
from app.services import job_service, match_service


@pytest.fixture()
def job(db):
    j = JobProfile(name="高级算法工程师",
                   hard_conditions={"min_education": "本科", "min_years": 5,
                                    "required_skills": ["Python"]},
                   score_rules=[{"dim": "技能匹配", "weight": 40, "desc": ""},
                                {"dim": "经验深度", "weight": 30, "desc": ""},
                                {"dim": "学历背景", "weight": 15, "desc": ""},
                                {"dim": "项目质量", "weight": 15, "desc": "由 AI 评估"}],
                   passing_threshold=70, extra_prompt="大模型微调经验优先")
    db.add(j)
    db.commit()
    return j


def _resume(db, name, edu, years, skills):
    r = ResumeFile(filename=f"{name}.txt", stored_path="uploads/x", status="completed")
    db.add(r)
    db.flush()
    db.add(ParseTask(resume_id=r.id, status="completed"))
    p = ParsedResume(resume_id=r.id, name=name, education=edu, major="计算机",
                     years_experience=years, skills=skills, strengths="实战丰富",
                     raw_json={"name": name, "education": edu,
                               "years_experience": years, "skills": skills,
                               "strengths": "实战丰富"})
    db.add(p)
    db.flush()
    db.add(TalentProfile(parsed_resume_id=p.id, candidate_name=name,
                         profile_title="测试画像", summary="s", tag_ids=[], abilities={}))
    db.commit()
    return p


def test_match_pass_and_detail(db, job):
    p = _resume(db, "陈宇", "硕士", 6, ["Python", "PyTorch", "大模型"])
    profile = db.query(TalentProfile).filter_by(parsed_resume_id=p.id).first()
    m = match_service.match_one(db, job, p, profile)
    db.commit()
    assert m.hard_passed is True
    assert m.total_score >= 70 and m.passed is True
    assert 0 < m.llm_score <= 100
    dims = {d["item"] for d in m.condition_detail}
    assert "最低学历" in dims and "技能匹配" in dims and "项目质量" in dims
    agent_item = next(d for d in m.condition_detail if d["type"] == "agent")
    assert agent_item["max"] == 15


def test_match_hard_fail(db, job):
    p = _resume(db, "周建国", "大专", 18, ["PLC", "自动化"])
    profile = db.query(TalentProfile).filter_by(parsed_resume_id=p.id).first()
    m = match_service.match_one(db, job, p, profile)
    db.commit()
    assert m.hard_passed is False and m.passed is False
    assert "最低学历" in m.hard_failed_items and "必选技能 Python" in m.hard_failed_items


def test_match_upsert_overwrite(db, job):
    p = _resume(db, "王峰", "本科", 10, ["Java", "Python", "MySQL"])
    profile = db.query(TalentProfile).filter_by(parsed_resume_id=p.id).first()
    m1 = match_service.match_one(db, job, p, profile)
    db.commit()
    m2 = match_service.match_one(db, job, p, profile)
    db.commit()
    assert m1.id == m2.id  # 覆盖而非新增
    assert db.query(match_service.MatchResult).count() == 1


def test_job_weight_validation(db):
    with pytest.raises(BizError):
        job_service.create_job(db, JobUpsert(
            name="坏岗位", score_rules=[{"dim": "技能匹配", "weight": 40}],
            hard_conditions={"min_years": 0}))
    ok_job = job_service.create_job(db, JobUpsert(
        name="好岗位",
        score_rules=[{"dim": "技能匹配", "weight": 60}, {"dim": "项目质量", "weight": 40}],
        hard_conditions={"min_years": 0}))
    assert ok_job.id
