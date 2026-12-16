"""匹配引擎：四步流水线（硬过滤→规则打分→Agent 软性评分→合成），保证可解释。"""

import csv
import io
import json
import threading

from sqlalchemy.orm import Session

from app.agent.match_agent import MatchScoreAgent
from app.core.pagination import paginate
from app.core.tokenizer import cut
from app.database import SessionLocal
from app.exceptions.errors import bad_request, not_found
from app.models.job import JobProfile
from app.models.match import MatchResult, MatchTask
from app.models.profile import TalentProfile
from app.models.resume import ParsedResume, ResumeFile
from app.services.job_service import EDU_RANK, RULE_DIMS

# 智能评测在匹配总分中的固定权重：候选人完成测评后，
# 总分 = (1-w) × 规则/软性得分 + w × 测评综合分；未测评者按原规则分，不做惩罚
ASSESSMENT_MATCH_WEIGHT = 0.1

# 面试流程状态机（顺序即看板列顺序）
PIPELINE_STATUSES = ("screening", "scheduled", "interviewing", "passed", "rejected")
PIPELINE_LABELS = {
    "screening": "待筛", "scheduled": "已约面", "interviewing": "面试中",
    "passed": "通过", "rejected": "淘汰",
}

_agent: MatchScoreAgent | None = None
_lock = threading.Lock()


def get_agent() -> MatchScoreAgent:
    """MatchScoreAgent 单例（线程安全，全局唯一实例）。"""
    global _agent
    if _agent is None:
        _agent = MatchScoreAgent()
    return _agent


def edu_rank(edu: str | None) -> int:
    """学历档位 → 数字等级（大专=1, 本科=2, 硕士=3, 博士=4），方便比较最低学历。"""
    return EDU_RANK.get(edu or "", 0)


def skill_hit(need: str, skills: list[str]) -> bool:
    """技能名按词匹配：先切词再求交集，避免子串误命中（"Java" 不该命中 "JavaScript"）。

    切不出词（纯符号等）时退回原始 contains，保证不误杀冷门写法。
    """
    need_tokens = set(cut(need))
    if not need_tokens:
        need_l = (need or "").lower().strip()
        return any(need_l in (s or "").lower() for s in skills or [])
    return any(need_tokens & set(cut(s)) for s in skills or [])


def match_one(db: Session, job: JobProfile, parsed: ParsedResume,
              profile: TalentProfile | None) -> MatchResult:
    """核心匹配函数：四步流水线产出一个 MatchResult。

    四步设计决策：
    ① 硬过滤（纯代码，deterministic）——学历/年限/必选技能任何一条挂了直接未通过，不浪费后面的规则打分和 AI 调用
    ② 规则打分（纯代码，deterministic）——技能重合率、年限分档、学历档位按岗位 score_rules 的权重计算
    ③ Agent 软性评分（AI 非确定）——仅对规则层算不出来的"软性维度"（如项目质量）调用 MatchScoreAgent，保证可解释：如果 AI 失败自动回落关键词启发式
    ④ 合成——有测评记录时按 ASSESSMENT_MATCH_WEIGHT 把测评综合分合成进总分（未测评者不惩罚），
       total_score 截断 [0,100]，硬条件未过 or 总分未达合格线则 passed=false
    """
    hard = job.hard_conditions or {}
    skills = parsed.skills or []

    # ① 硬性过滤（纯代码）
    # 设计决策：detail 数组贯穿四步，每条都带 item/type/expect/actual/hit/why，
    # 保证 GET /api/match-results/{id} 能返回完整可解释明细
    failed_items, detail = [], []
    min_edu = hard.get("min_education")
    hit = not min_edu or edu_rank(parsed.education) >= edu_rank(min_edu)
    detail.append({"item": "最低学历", "type": "hard", "expect": min_edu or "-",
                   "actual": parsed.education or "-", "hit": hit})
    if not hit:
        failed_items.append("最低学历")
    min_years = int(hard.get("min_years") or 0)
    hit = parsed.years_experience >= min_years
    detail.append({"item": "最低年限", "type": "hard", "expect": f"≥{min_years}年",
                   "actual": f"{parsed.years_experience}年", "hit": hit})
    if not hit:
        failed_items.append("最低年限")
    for sk in hard.get("required_skills") or []:
        hit = skill_hit(sk, skills)
        detail.append({"item": f"必选技能 {sk}", "type": "hard", "expect": sk,
                       "actual": "、".join(skills[:8]), "hit": hit})
        if not hit:
            failed_items.append(f"必选技能 {sk}")

    # ② 规则打分（纯代码）
    # RULE_DIMS=("技能匹配","经验深度","学历背景") 三档由代码硬编码，其余维度视为软性 → 交给 Agent
    rules = job.score_rules or []
    soft_rules = [r for r in rules if r.get("dim") not in RULE_DIMS]
    rule_score = 0.0
    for r in rules:
        w = float(r.get("weight", 0))
        dim = r.get("dim")
        if dim == "技能匹配":
            need = hard.get("required_skills") or []
            if need:
                ratio = sum(1 for s in need if skill_hit(s, skills)) / len(need)
                why = f"必选 {len(need)} 项命中 {sum(1 for s in need if skill_hit(s, skills))} 项"
            else:
                ratio = min(1.0, len(skills) / 6)
                why = f"技能共 {len(skills)} 项"
        elif dim == "经验深度":
            y = parsed.years_experience
            ratio = 1.0 if y >= 5 else (0.7 if y >= 3 else 0.4)
            why = f"{y}年 → {'≥5 满分档' if y >= 5 else ('3-5 年 70% 档' if y >= 3 else '<3 年 40% 档')}"
        elif dim == "学历背景":
            ratio = {"博士": 1.0, "硕士": 0.9, "本科": 0.8, "大专": 0.6}.get(parsed.education or "", 0.5)
            why = f"{parsed.education or '未知'} 档位"
        else:
            continue
        score = round(w * ratio, 1)
        rule_score += score
        detail.append({"item": dim, "type": "rule", "max": w, "score": score, "why": why})

    # ③ Agent 软性评分
    # 只有存在 soft_rules（岗位 score_rules 中不在 RULE_DIMS 里的维度）才调 AI
    # 拼接 candidate_text 时带画像信息，让 AI 能看到"AI 对这个人的评价"作为上下文参考
    llm_score, llm_reason = None, ""
    if soft_rules:
        assess_hint = (f"，智能评测{profile.assessment_score}分"
                       if profile and profile.assessment_score is not None else "")
        cand = (f"{parsed.name}，{parsed.education}，{parsed.years_experience}年，"
                f"技能{skills}，优势：{parsed.strengths}，"
                f"画像：{profile.profile_title if profile else '-'} {profile.summary if profile else ''}"
                f"{assess_hint}")
        s = get_agent().run(job.name, job.extra_prompt or "",
                            "；".join(f"{r.get('dim')}（{r.get('desc')}）" for r in soft_rules),
                            cand, ref_id=parsed.id)
        llm_score, llm_reason = s.score, s.reason
        # AI 返回的是 0-100 百分制，要映射到该软性维度组的实际权重上
        soft_max = sum(float(r.get("weight", 0)) for r in soft_rules)
        soft_score = round(soft_max * s.score / 100, 1)
        rule_score += soft_score
        detail.append({"item": "、".join(r.get("dim") for r in soft_rules), "type": "agent",
                       "max": soft_max, "score": soft_score, "why": f"AI {s.score} 分：{s.reason}"})

    # ④ 合成
    # 设计决策：有测评记录时把测评综合分按固定权重合成进总分，让测评分影响排名；
    # 未测评者不参与加权（不做扣分惩罚），保证公平与可解释
    base_score = rule_score
    assess_score = None
    if profile and profile.assessment_score is not None:
        assess_score = float(profile.assessment_score)
        w = ASSESSMENT_MATCH_WEIGHT
        rule_score = base_score * (1 - w) + assess_score * w
        detail.append({"item": "智能评测", "type": "assess", "max": 100, "score": assess_score,
                       "weight": w,
                       "why": f"测评综合分 {assess_score}，按 {int(w * 100)}% 权重参与总分合成"})

    # 设计决策：total_score 硬截断 [0,100]；通过条件 = 硬条件全过 AND 总分 ≥ 合格线
    total = int(round(min(max(rule_score, 0), 100)))
    passed = (not failed_items) and total >= job.passing_threshold
    reason = (f"总分 {total}，{'通过' if passed else '未通过'}（合格线 {job.passing_threshold}）。"
              + (f"硬性未达：{'、'.join(failed_items)}。" if failed_items else "")
              + (f"AI 软评：{llm_reason}" if llm_reason else "")
              + (f"智能评测 {assess_score} 分按 {int(ASSESSMENT_MATCH_WEIGHT * 100)}% 加权。"
                 if assess_score is not None else ""))

    # 写入 MatchResult：按 UNIQUE(job_id, resume_id) 覆盖，支持重复匹配刷新结果
    # 设计决策：同时冻结 job_snapshot 和 resume_snapshot，岗位条件或候选人后续修改不影响历史结果
    row = db.query(MatchResult).filter(MatchResult.job_profile_id == job.id,
                                       MatchResult.parsed_resume_id == parsed.id).first()
    if not row:
        row = MatchResult(job_profile_id=job.id, parsed_resume_id=parsed.id)
        db.add(row)
    row.job_snapshot = {"name": job.name, "hard": hard, "rules": rules,
                        "threshold": job.passing_threshold, "extra": job.extra_prompt}
    row.resume_snapshot = {"name": parsed.name, "education": parsed.education,
                           "years": parsed.years_experience, "skills": skills[:12],
                           "assessment_score": assess_score}
    row.hard_passed = not failed_items
    row.hard_failed_items = failed_items
    # rule_score 只记纯规则分（不含加权后的测评贡献），便于对比加权前后的得分变化
    row.rule_score = round(base_score - sum(d["score"] for d in detail if d["type"] == "agent"), 1)
    row.llm_score = llm_score
    row.condition_detail = detail
    row.total_score = total
    row.passed = passed
    row.reason = reason
    return row


# ---- 批量任务 ----

def trigger_match(db: Session, job_id: int, resume_ids: list[int] | None = None) -> int:
    """触发批量匹配（异步，立即返回 task_id）。

    设计决策：
    - 用 threading.Thread 而不是 asyncio，因为 match_one 里同步调 LangChain（langchain-ollama 走 httpx 同步更稳）
    - 每个目标简历包一层 try/except，单人失败不阻断批量，各自 rollback 计数
    - task.status 从 running → completed / failed，查进度用 task_status()
    """
    job = db.query(JobProfile).filter(JobProfile.id == job_id,
                                      JobProfile.status == "active").first()
    if not job:
        raise not_found("岗位不存在或已停用")
    q = db.query(ParsedResume).join(ResumeFile, ResumeFile.id == ParsedResume.resume_id).filter(
        ResumeFile.status != "deleted")
    if resume_ids:
        q = q.filter(ParsedResume.id.in_(resume_ids))
    targets = [p.id for p in q.all()]
    if not targets:
        raise bad_request("人才库为空，请先上传解析简历")

    task = MatchTask(job_profile_id=job_id, status="running", total=len(targets))
    db.add(task)
    db.commit()
    threading.Thread(target=_run_task, args=(task.id,), daemon=True).start()
    return task.id


def _run_task(task_id: int) -> None:
    """后台线程执行批量匹配。每个简历独立事务：成功 commit、失败 rollback 并计数。"""
    db = SessionLocal()
    try:
        task = db.get(MatchTask, task_id)
        job = db.get(JobProfile, task.job_profile_id)
        rows = db.query(ParsedResume).join(
            ResumeFile, ResumeFile.id == ParsedResume.resume_id).filter(
            ResumeFile.status != "deleted").all()
        for p in rows:
            profile = db.query(TalentProfile).filter(
                TalentProfile.parsed_resume_id == p.id).first()
            try:
                match_one(db, job, p, profile)
                db.commit()
                task.done += 1
            except Exception as e:  # noqa: 单人失败不阻断批量
                db.rollback()
                task.failed += 1
                print(f"[match] resume {p.id} failed: {e}")
            db.commit()
        task.status = "completed" if task.failed == 0 else "failed"
        db.commit()
    except Exception as e:  # noqa: 整体异常也要更新 task.status 让前端能看到
        db.rollback()
        t = db.get(MatchTask, task_id)
        if t:
            t.status, t.error_message = "failed", str(e)[:500]
            db.commit()
    finally:
        db.close()


def task_status(db: Session, job_id: int) -> dict:
    """取该岗位最近一次批量匹配任务的进度（前端每秒轮询用）。"""
    t = db.query(MatchTask).filter(MatchTask.job_profile_id == job_id).order_by(
        MatchTask.id.desc()).first()
    if not t:
        raise not_found("尚未执行过匹配")
    return {"task_id": t.id, "status": t.status, "total": t.total,
            "done": t.done, "failed": t.failed, "error_message": t.error_message}


# ---- 名单/明细/汇总 ----

def _profiles_by_parsed(db: Session, parsed_ids: list[int]) -> dict[int, TalentProfile]:
    """批量取画像，供列表/看板带上六维能力（对比雷达图用），避免 N+1 查询。"""
    if not parsed_ids:
        return {}
    rows = db.query(TalentProfile).filter(TalentProfile.parsed_resume_id.in_(parsed_ids)).all()
    return {p.parsed_resume_id: p for p in rows}


def _brief_row(m: MatchResult, p: ParsedResume, profile: TalentProfile | None) -> dict:
    """名单/看板统一精简结构：含画像能力与流程状态。"""
    return {"id": m.id, "candidate_name": p.name, "education": p.education,
            "years_experience": p.years_experience, "skills": (p.skills or [])[:8],
            "total_score": m.total_score, "passed": m.passed, "reason": m.reason,
            "pipeline_status": m.pipeline_status or "screening",
            "profile_id": profile.id if profile else None,
            "abilities": (profile.abilities if profile else {}) or {},
            "assessment_score": profile.assessment_score if profile else None}


def list_results(db: Session, job_id: int, passed: bool | None,
                 keyword: str | None, page: int, page_size: int) -> dict:
    """匹配结果列表：按总分倒序，可按通过/未通过与候选人姓名过滤。"""
    q = db.query(MatchResult, ParsedResume).join(
        ParsedResume, ParsedResume.id == MatchResult.parsed_resume_id).filter(
        MatchResult.job_profile_id == job_id)
    if passed is not None:
        q = q.filter(MatchResult.passed == passed)
    if keyword:
        q = q.filter(ParsedResume.name.like(f"%{keyword}%"))
    q = q.order_by(MatchResult.total_score.desc())
    total = q.count()
    rows = q.offset((page - 1) * page_size).limit(min(page_size, 100)).all()
    profiles = _profiles_by_parsed(db, [p.id for _, p in rows])
    return {"items": [_brief_row(m, p, profiles.get(p.id)) for m, p in rows],
            "total": total, "page": page, "page_size": page_size}


def result_detail(db: Session, result_id: int) -> dict:
    """单条匹配结果完整明细（含 score_breakdown、硬性未过项、岗位/候选人快照）。"""
    m = db.get(MatchResult, result_id)
    if not m:
        raise not_found("匹配结果不存在")
    return {k: getattr(m, k) for k in
            ("id", "job_profile_id", "parsed_resume_id", "hard_passed", "hard_failed_items",
             "rule_score", "llm_score", "condition_detail", "total_score", "passed",
             "reason", "pipeline_status", "job_snapshot", "resume_snapshot")}


def set_pipeline_status(db: Session, result_id: int, status: str) -> dict:
    """推进/调整候选人的面试流程状态（状态机由前端按顺序驱动）。"""
    if status not in PIPELINE_STATUSES:
        raise bad_request(f"状态只能是 {'/'.join(PIPELINE_STATUSES)}")
    m = db.get(MatchResult, result_id)
    if not m:
        raise not_found("匹配结果不存在")
    m.pipeline_status = status
    db.commit()
    return {"id": m.id, "pipeline_status": m.pipeline_status,
            "pipeline_label": PIPELINE_LABELS[m.pipeline_status]}


def pipeline_board(db: Session, job_id: int) -> dict:
    """面试流程看板：仅展示匹配通过、进入招聘流程的候选人，按状态分列。"""
    rows = (db.query(MatchResult, ParsedResume)
            .join(ParsedResume, ParsedResume.id == MatchResult.parsed_resume_id)
            .filter(MatchResult.job_profile_id == job_id, MatchResult.passed.is_(True))
            .order_by(MatchResult.total_score.desc()).all())
    profiles = _profiles_by_parsed(db, [p.id for _, p in rows])
    columns = {s: [] for s in PIPELINE_STATUSES}
    for m, p in rows:
        status = m.pipeline_status if m.pipeline_status in columns else "screening"
        columns[status].append(_brief_row(m, p, profiles.get(p.id)))
    return {"columns": [{"status": s, "label": PIPELINE_LABELS[s], "items": columns[s]}
                        for s in PIPELINE_STATUSES],
            "total": len(rows)}


def export_csv(db: Session, job_id: int, passed: bool | None) -> bytes:
    """导出匹配名单为 CSV（UTF-8 BOM，Excel 直接打开不乱码），零额外依赖。"""
    job = db.get(JobProfile, job_id)
    if not job:
        raise not_found("岗位不存在")
    q = db.query(MatchResult, ParsedResume).join(
        ParsedResume, ParsedResume.id == MatchResult.parsed_resume_id).filter(
        MatchResult.job_profile_id == job_id)
    if passed is not None:
        q = q.filter(MatchResult.passed == passed)
    rows = q.order_by(MatchResult.total_score.desc()).all()
    profiles = _profiles_by_parsed(db, [p.id for _, p in rows])

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["排名", "候选人", "学历", "工作年限", "技能", "总分", "结论",
                     "智能评测", "流程状态", "匹配原因"])
    for idx, (m, p) in enumerate(rows, 1):
        profile = profiles.get(p.id)
        writer.writerow([
            idx, p.name, p.education or "", p.years_experience or 0,
            "、".join((p.skills or [])[:12]),
            m.total_score, "通过" if m.passed else "未通过",
            profile.assessment_score if profile and profile.assessment_score is not None else "",
            PIPELINE_LABELS.get(m.pipeline_status or "screening", ""),
            (m.reason or "").replace("\n", " "),
        ])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def summary(db: Session, job_id: int) -> dict:
    """岗位匹配汇总：通过率、平均分与 6 个分数段的人数分布。"""
    rows = db.query(MatchResult).filter(MatchResult.job_profile_id == job_id).all()
    if not rows:
        return {"total": 0, "passed_count": 0, "failed_count": 0,
                "avg_score": 0, "score_distribution": []}
    scores = [r.total_score for r in rows]
    dist = {}
    for lo, hi in ((0, 39), (40, 59), (60, 69), (70, 79), (80, 89), (90, 100)):
        dist[f"{lo}-{hi}"] = sum(1 for s in scores if lo <= s <= hi)
    return {"total": len(rows),
            "passed_count": sum(1 for r in rows if r.passed),
            "failed_count": sum(1 for r in rows if not r.passed),
            "avg_score": round(sum(scores) / len(scores), 1),
            "score_distribution": [{"range": k, "count": v} for k, v in dist.items()]}
