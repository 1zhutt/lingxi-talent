"""人才画像服务：解析完成自动生成、查询、重新生成、向量写入。"""

from sqlalchemy.orm import Session

from app.agent.embeddings import HashEmbeddings  # noqa: 供测试引用
from app.agent.llm import get_embeddings
from app.agent.prompts import ABILITY_WEIGHTS
from app.agent.profile_agent import ProfileAgent
from app.config import settings
from app.core.pagination import paginate
from app.exceptions.errors import bad_request, not_found
from app.models.profile import TalentProfile, TalentTag
from app.models.resume import ParsedResume
from app.models.system import LLMCallLog

_agent: ProfileAgent | None = None
_interpret_agent = None
# 六维能力权重统一定义在 app.agent.prompts，提示词 rubric 与综合指数共用同一份


def get_profile_agent() -> ProfileAgent:
    """ProfileAgent 单例（首次调用时构造，复用 LangChain 链避免重复加载提示词）。"""
    global _agent
    if _agent is None:
        _agent = ProfileAgent()
    return _agent


def get_interpret_agent():
    """雷达解读 Agent 单例（延迟导入，避免启动时构造 LangChain 链）。"""
    global _interpret_agent
    if _interpret_agent is None:
        from app.agent.interpret_agent import InterpretAgent
        _interpret_agent = InterpretAgent()
    return _interpret_agent


def interpret_profiles(db: Session, profile_ids: list[int]) -> dict:
    """AI 解读六维雷达：支持单人，或 2-4 人对比。

    只读取画像已有分数与摘要，不重新打分；LLM 不可用时由规则模板兜底。
    """
    if not profile_ids:
        raise bad_request("请至少选择一位候选人")
    profiles = []
    for pid in profile_ids[:4]:
        p = db.get(TalentProfile, pid)
        if p and p.status != "deleted":
            profiles.append(p)
    if not profiles:
        raise not_found("候选人画像不存在")

    candidates = []
    for p in profiles:
        parsed = db.get(ParsedResume, p.parsed_resume_id)
        candidates.append({
            "name": p.candidate_name,
            "index": _ability_index(p.abilities),
            "abilities": p.abilities or {},
            "summary": (p.summary or "")[:300],
            "strengths": (p.strengths or [])[:5],
            "weaknesses": (p.weaknesses or [])[:5],
            "skills": (parsed.skills if parsed else [])[:12],
            "years_experience": parsed.years_experience if parsed else None,
            "education": parsed.education if parsed else None,
        })
    result = get_interpret_agent().run(candidates, ref_id=profiles[0].id)
    return {"profile_ids": [p.id for p in profiles], **result.model_dump()}


def active_tag_names(db: Session) -> list[str]:
    """取所有 active 标签名——作为画像 Agent 提示词里的白名单。

    设计决策：每次画像生成前实时查 DB，不用缓存，避免停用新标签后白名单不更新的问题。
    """
    return [t.name for t in db.query(TalentTag).filter(
        TalentTag.status == "active").order_by(TalentTag.id).all()]


def build_profile_text(parsed: ParsedResume, profile: TalentProfile) -> str:
    """拼接画像向量化用的文本（取关键信息压缩成一段，避免嵌入噪声）。"""
    tags = ",".join(str(t) for t in (profile.tag_ids or []))
    return (f"{parsed.name} {parsed.education or ''} {parsed.major or ''} "
            f"{parsed.years_experience}年 "
            f"技能:{','.join(parsed.skills or [])} "
            f"优势:{parsed.strengths or ''} 画像:{profile.profile_title} "
            f"评语:{profile.summary} 标签id:{tags}")


def generate_for_parsed(db: Session, parsed_resume_id: int) -> TalentProfile:
    """生成（或刷新）某人的画像，含向量。"""
    parsed = db.get(ParsedResume, parsed_resume_id)
    if not parsed:
        raise not_found("简历解析结果不存在")

    # 1) 调画像 Agent：模型只能从 active 标签白名单里选标签
    whitelist = active_tag_names(db)
    fields = parsed.raw_json or {}
    data = get_profile_agent().run(fields, whitelist, ref_id=parsed_resume_id)

    # 2) 标签名 → 标签 id，模型返回的不在白名单内的标签自动丢弃
    name_to_id = {t.name: t.id for t in db.query(TalentTag).filter(
        TalentTag.name.in_(data.tag_names)).all()}
    tag_ids = [name_to_id[n] for n in data.tag_names if n in name_to_id]

    # 3) 同一份解析结果只保留一条画像，重复生成即覆盖
    emb = get_embeddings()
    profile = db.query(TalentProfile).filter(
        TalentProfile.parsed_resume_id == parsed_resume_id).first()
    if not profile:
        profile = TalentProfile(parsed_resume_id=parsed_resume_id)
        db.add(profile)
    profile.candidate_name = parsed.name
    profile.profile_title = data.profile_title
    profile.summary = data.summary
    profile.strengths = data.strengths
    profile.weaknesses = data.weaknesses
    profile.abilities = data.abilities
    profile.dimensions = list(data.abilities.keys())
    profile.tag_ids = tag_ids
    profile.recommendation = data.recommendation
    profile.status = "active"

    # 向量：失败不阻断画像主流程
    try:
        vec = emb.embed_query(build_profile_text(parsed, profile))
        profile.embedding = vec
        profile.embedding_model = (settings.embed_model
                                   if not isinstance(emb, HashEmbeddings)
                                   else "hash-256")
    except Exception:
        profile.embedding = None
        profile.embedding_model = None
    db.commit()
    db.refresh(profile)
    return profile


def on_resume_parsed(db: Session, parsed_resume_id: int) -> None:
    """parse_service 解析成功后的钩子：画像自动生成（失败不影响解析结果）。"""
    try:
        generate_for_parsed(db, parsed_resume_id)
    except Exception as e:  # noqa: 画像失败仅记日志，由重新生成接口补救
        print(f"[profile] auto-generate failed for {parsed_resume_id}: {e}")


def list_profiles(db: Session, tag_ids: list[int] | None, keyword: str | None,
                  page: int, page_size: int) -> dict:
    """画像分页列表（仅 active）。

    标签支持多选：命中任意一个所选标签即保留（OR 语义）。
    因为 tag_ids 是 JSON 数组、SQLite 不便做数组包含查询，先全量取出再在内存过滤，
    然后再分页——这样 total 才是筛选后的真实总数，而不是当前页条数。
    """
    q = db.query(TalentProfile).filter(TalentProfile.status == "active")
    if keyword:
        q = q.filter(TalentProfile.candidate_name.like(f"%{keyword}%"))

    rows = q.order_by(TalentProfile.id.desc()).all()
    if tag_ids:
        rows = [p for p in rows if set(tag_ids) & set(p.tag_ids or [])]

    total = len(rows)
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    start = (page - 1) * page_size
    page_rows = rows[start:start + page_size]
    scored = _scored_by_map(db, [p.parsed_resume_id for p in page_rows])
    return {
        "items": [_brief(p, scored.get(p.parsed_resume_id)) for p in page_rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def _scored_by_map(db: Session, profile_ids: list[int]) -> dict[int, str]:
    """从最近一次 profile_gen 调用日志反推评分来源：ollama→ai，rule→rule。

    不新增数据库字段，避免给已有 SQLite 库做迁移；日志量级很小，一次批量查询即可。
    """
    if not profile_ids:
        return {}
    logs = (db.query(LLMCallLog)
            .filter(LLMCallLog.purpose == "profile_gen",
                    LLMCallLog.ref_type == "profile",
                    LLMCallLog.ref_id.in_(profile_ids))
            .order_by(LLMCallLog.id.desc()).all())
    result: dict[int, str] = {}
    for log in logs:
        if log.ref_id in result:
            continue
        result[log.ref_id] = "ai" if log.adapter == "ollama" else "rule"
    return result


def _ability_index(abilities: dict | None) -> float | None:
    """按固定权重把六维合成 0-100 的综合能力指数，便于跨画像横向比较。"""
    if not abilities:
        return None
    total = 0.0
    for dim, weight in ABILITY_WEIGHTS.items():
        try:
            total += float(abilities.get(dim) or 0) * weight
        except (TypeError, ValueError):
            continue
    return round(total, 1)


def _brief(p: TalentProfile, scored_by: str | None = None) -> dict:
    """卡片墙所需精简字段；summary 截断到 80 字，详情接口再返回完整内容。"""
    return {"id": p.id, "parsed_resume_id": p.parsed_resume_id,
            "candidate_name": p.candidate_name, "profile_title": p.profile_title,
            "tag_ids": p.tag_ids, "summary": (p.summary or "")[:80],
            "has_embedding": bool(p.embedding), "status": p.status,
            "scored_by": scored_by,
            # 智能评测板块选人列表需要：是否已评测与能力指数
            "assessment_score": p.assessment_score,
            "ability_index": _ability_index(p.abilities)}


def profile_archive(db: Session, profile_id: int) -> dict:
    """候选人 360° 档案：把分散在画像、简历、匹配、测评、流程的信息聚合到一张卡片上。

    返回结构：
    - profile: 画像基本信息
    - resume: 简历快照
    - timeline: 时间线事件（match / assessment / pipeline 状态变更）
    - match_records: 所有匹配记录（精简版）
    - assessments: 所有测评记录（精简版）
    """
    from app.models.assessment import Assessment
    from app.models.job import JobProfile
    from app.models.match import MatchResult
    from app.models.resume import ParsedResume

    p = db.get(TalentProfile, profile_id)
    if not p or p.status == "deleted":
        raise not_found("画像不存在")

    parsed = db.get(ParsedResume, p.parsed_resume_id)

    # 匹配记录
    matches = (db.query(MatchResult)
               .filter(MatchResult.parsed_resume_id == p.parsed_resume_id)
               .order_by(MatchResult.matched_at.desc()).all())
    match_records = []
    for m in matches:
        job = db.get(JobProfile, m.job_profile_id)
        match_records.append({
            "id": m.id,
            "job_name": job.name if job else "(已删除岗位)",
            "total_score": m.total_score,
            "passed": m.passed,
            "pipeline_status": m.pipeline_status,
            "matched_at": m.matched_at.isoformat() if m.matched_at else None,
            "reason": m.reason,
        })

    # 测评记录
    assessments = (db.query(Assessment)
                   .filter(Assessment.profile_id == profile_id)
                   .order_by(Assessment.finished_at.desc()).all())
    assessment_records = []
    for a in assessments:
        assessment_records.append({
            "id": a.id,
            "total_score": a.total_score,
            "dimension_scores": a.dimension_scores or {},
            "status": a.status,
            "beta": a.beta,
            "finished_at": a.finished_at.isoformat() if a.finished_at else None,
            "question_count": len(a.questions or []),
        })

    # 时间线：按时间倒序，最新在前
    timeline = []
    for m in matches:
        timeline.append({
            "type": "match",
            "time": m.matched_at.isoformat() if m.matched_at else "",
            "label": f"匹配岗位：{(db.get(JobProfile, m.job_profile_id) or type('J',(),{'name':'(已删除)'})).name}",
            "detail": f"得分 {m.total_score} · {'通过' if m.passed else '未通过'} · 流程 {m.pipeline_status}",
            "job_id": m.job_profile_id,
            "result_id": m.id,
        })
    for a in assessments:
        if a.finished_at:
            timeline.append({
                "type": "assessment",
                "time": a.finished_at.isoformat(),
                "label": f"完成智能评测",
                "detail": f"综合分 {a.total_score} · {len(a.questions or [])} 题",
                "assessment_id": a.id,
            })
    timeline.sort(key=lambda e: e["time"], reverse=True)

    return {
        "profile": {
            "id": p.id, "candidate_name": p.candidate_name,
            "profile_title": p.profile_title, "summary": p.summary,
            "strengths": p.strengths, "weaknesses": p.weaknesses,
            "abilities": p.abilities, "ability_index": _ability_index(p.abilities),
            "assessment_score": p.assessment_score,
            "tag_ids": p.tag_ids, "status": p.status,
            "last_assessment_at": p.last_assessment_at.isoformat() if p.last_assessment_at else None,
        },
        "resume": {
            "name": parsed.name if parsed else None,
            "education": parsed.education if parsed else None,
            "years_experience": parsed.years_experience if parsed else None,
            "skills": (parsed.skills if parsed else []) or [],
            "parsed_resume_id": p.parsed_resume_id,
        },
        "match_records": match_records,
        "assessments": assessment_records,
        "timeline": timeline,
    }


def profile_detail(db: Session, profile_id: int) -> dict:
    """画像详情：基础信息 + 完整评语 + 六维能力 + 标签对象。"""
    p = db.get(TalentProfile, profile_id)
    if not p or p.status == "deleted":
        raise not_found("画像不存在")
    tags = db.query(TalentTag).filter(TalentTag.id.in_(p.tag_ids or [])).all()
    scored = _scored_by_map(db, [p.parsed_resume_id]).get(p.parsed_resume_id)
    # 关联简历 id，供前端画像详情跳转到简历原文
    parsed = db.get(ParsedResume, p.parsed_resume_id)
    resume_id = parsed.resume_id if parsed else None
    # 综合能力指数：有评测记录时按 beta 合成画像分与测评分
    from app.services.assessment_service import ability_index_with_assessment
    final_index = ability_index_with_assessment(p)
    return {**_brief(p, scored), "summary": p.summary, "strengths": p.strengths,
            "weaknesses": p.weaknesses, "abilities": p.abilities,
            "ability_index": final_index,
            "ability_weights": ABILITY_WEIGHTS,
            "recommendation": p.recommendation,
            "resume_id": resume_id,
            "assessment_score": p.assessment_score,
            "assessment_dimensions": p.assessment_dimensions,
            "assessment_beta": p.assessment_beta,
            "last_assessment_at": p.last_assessment_at.isoformat() if p.last_assessment_at else None,
            "tags": [{"id": t.id, "name": t.name, "category": t.category} for t in tags]}
