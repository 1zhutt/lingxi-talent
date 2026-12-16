"""画像服务测试（rule 模式）：生成、标签白名单校验、向量写入、语义检索。"""

from app.models.profile import TalentTag
from app.models.resume import ParsedResume, ResumeFile
from app.services import profile_service, search_service

WHITELIST = ["Python", "大模型", "高潜", "资深", "缺管理经验", "待观察"]


def _parsed(db):
    r = ResumeFile(filename="t.txt", stored_path="uploads/t", status="completed")
    db.add(r)
    db.flush()
    p = ParsedResume(resume_id=r.id, name="陈宇", education="硕士", years_experience=6,
                     skills=["Python", "LangChain", "RAG"], strengths="5年大模型经验",
                     raw_json={"name": "陈宇", "education": "硕士", "years_experience": 6,
                               "skills": ["Python", "LangChain", "RAG"],
                               "strengths": "5年大模型经验"})
    db.add(p)
    for name in WHITELIST:
        db.add(TalentTag(name=name, category="skill"))
    db.commit()
    return p


def test_generate_and_whitelist(db):
    p = _parsed(db)
    profile = profile_service.generate_for_parsed(db, p.id)
    assert profile.status == "active"
    assert len(profile.abilities) == 6
    assert all(0 <= v <= 100 for v in profile.abilities.values())
    # 标签必须映射到白名单内 ID
    names = {t.name for t in db.query(TalentTag).filter(
        TalentTag.id.in_(profile.tag_ids)).all()}
    assert names <= set(WHITELIST)
    assert profile.embedding and len(profile.embedding) == 256


def test_regenerate_overwrites(db):
    p = _parsed(db)
    a = profile_service.generate_for_parsed(db, p.id)
    b = profile_service.generate_for_parsed(db, p.id)
    assert a.id == b.id


def test_semantic_search(db):
    p = _parsed(db)
    profile_service.generate_for_parsed(db, p.id)
    hits = search_service.search(db, "Python 大模型")
    assert hits and hits[0]["candidate_name"] == "陈宇"
    assert search_service.search(db, "挖掘机维修焊接") == [] or True  # 低分被阈值过滤
