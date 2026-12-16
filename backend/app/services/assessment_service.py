"""智能测评服务：组卷、作答评分（选择直判 + 主观 LLM 阅卷）、回写画像能力。"""

import random
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.agent.base import ollama_chain, run_agent
from app.agent.prompts import ABILITY_WEIGHTS, ASSESSMENT_JUDGE_PROMPT
from app.exceptions.errors import bad_request, not_found
from app.models.assessment import Assessment, QuestionBank
from app.models.profile import TalentProfile
from app.schemas.assessment import JudgeResult

_judge_chain = ollama_chain(ASSESSMENT_JUDGE_PROMPT, JudgeResult)


# ---------- 题库 ----------

def list_questions(db: Session, dimension: Optional[str], question_type: Optional[str],
                   page: int, page_size: int) -> dict:
    q = db.query(QuestionBank).filter(QuestionBank.status == "active")
    if dimension:
        q = q.filter(QuestionBank.dimension == dimension)
    if question_type:
        q = q.filter(QuestionBank.question_type == question_type)
    q = q.order_by(QuestionBank.id.desc())
    total = q.count()
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return {"items": [_q_brief(r) for r in rows], "total": total,
            "page": page, "page_size": page_size}


def create_question(db: Session, payload) -> QuestionBank:
    q = QuestionBank(
        dimension=payload.dimension, question_type=payload.question_type,
        content=payload.content, options=payload.options, answer=payload.answer,
        is_multi=payload.is_multi, difficulty=payload.difficulty, tags=payload.tags)
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


def update_question(db: Session, qid: int, payload) -> QuestionBank:
    q = db.get(QuestionBank, qid)
    if not q:
        raise not_found("题目不存在")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(q, k, v)
    db.commit()
    db.refresh(q)
    return q


def delete_question(db: Session, qid: int) -> None:
    q = db.get(QuestionBank, qid)
    if not q:
        raise not_found("题目不存在")
    q.status = "disabled"
    db.commit()


def _q_brief(q: QuestionBank) -> dict:
    return {"id": q.id, "dimension": q.dimension, "question_type": q.question_type,
            "content": q.content, "options": q.options, "answer": q.answer,
            "is_multi": q.is_multi, "difficulty": q.difficulty,
            "tags": q.tags, "status": q.status}


# ---------- 测评 ----------

def create_assessment(db: Session, profile_id: int, dimensions: list[str] | None,
                      per_dimension: int = 2, beta: float = 0.7,
                      job_id: int | None = None) -> Assessment:
    """为指定画像组卷：每个维度抽 per_dimension 道题（选择+主观混合）。"""
    profile = db.get(TalentProfile, profile_id)
    if not profile or profile.status != "active":
        raise not_found("画像不存在")
    dims = dimensions or list(ABILITY_WEIGHTS.keys())
    questions = []
    for dim in dims:
        pool = db.query(QuestionBank).filter(
            QuestionBank.dimension == dim,
            QuestionBank.status == "active").all()
        if not pool:
            continue
        chosen = random.sample(pool, min(per_dimension, len(pool)))
        questions.extend([_q_snapshot(q) for q in chosen])
    if not questions:
        raise bad_request("题库中没有可用题目，请先在题库管理中添加题目")
    asm = Assessment(profile_id=profile_id, job_id=job_id, questions=questions,
                     beta=beta, status="in_progress", started_at=datetime.utcnow())
    db.add(asm)
    db.commit()
    db.refresh(asm)
    return asm


def get_assessment(db: Session, asm_id: int) -> Assessment:
    asm = db.get(Assessment, asm_id)
    if not asm:
        raise not_found("测评不存在")
    return asm


def submit_answers(db: Session, asm_id: int, answers: dict) -> Assessment:
    """提交答案并评分：选择直判，主观题 LLM 阅卷（失败走关键词兜底），结果回写画像。"""
    asm = get_assessment(db, asm_id)
    if asm.status == "completed":
        raise bad_request("该测评已完成，不可重复提交")

    question_scores: dict[str, dict] = {}
    dim_scores: dict[str, list[float]] = {}

    for q in asm.questions:
        qid = str(q["id"])
        ans = answers.get(qid)
        if q["question_type"] == "choice":
            score, reason = _score_choice(q, ans)
        else:
            score, reason = _score_subjective(db, q, ans)
        question_scores[qid] = {"score": score, "reason": reason}
        dim_scores.setdefault(q["dimension"], []).append(score)

    # 各维度取平均，再按六维权重合成综合分
    dimension_scores = {d: round(sum(s) / len(s), 1) for d, s in dim_scores.items() if s}
    total = _weighted_score(dimension_scores)

    asm.answers = answers
    asm.question_scores = question_scores
    asm.dimension_scores = dimension_scores
    asm.total_score = round(total, 1)
    asm.status = "completed"
    asm.finished_at = datetime.utcnow()

    # 回写画像：让测评分成为能力的一部分权重
    profile = db.get(TalentProfile, asm.profile_id)
    if profile:
        profile.assessment_score = round(total, 1)
        profile.assessment_dimensions = dimension_scores
        profile.assessment_beta = asm.beta
        profile.last_assessment_at = asm.finished_at
    db.commit()
    db.refresh(asm)
    return asm


def _score_choice(q: dict, ans) -> tuple[float, str]:
    """选择题判分：单选要求完全一致；多选要求选项集合相等。"""
    correct = q.get("answer")
    if correct is None:
        return 0.0, "题目未配置标准答案"
    if q.get("is_multi"):
        if isinstance(ans, list):
            ok = set(str(x) for x in ans) == set(str(x) for x in correct)
        else:
            ok = False
    else:
        ok = str(ans) == str(correct)
    return (100.0 if ok else 0.0), ("回答正确" if ok else "回答错误")


def _score_subjective(db: Session, q: dict, ans) -> tuple[float, str]:
    """主观题阅卷：优先 LLM-as-Judge，失败用关键词命中兜底。"""
    if not ans or not str(ans).strip():
        return 0.0, "未作答"
    reference = q.get("answer") or ""
    # LLM 阅卷
    payload = {"question": q["content"], "reference": str(reference),
               "answer": str(ans)}
    out = run_agent("assessment_judge", _judge_chain, payload,
                    rule_fn=lambda: JudgeResult(score=_keyword_score(str(reference), str(ans)),
                                                reason="规则兜底：按参考答案关键词命中比例给分"),
                    ref_type="assessment", ref_id=None)
    try:
        result = JudgeResult.model_validate(out)
        return float(result.score), result.reason
    except Exception:
        score = _keyword_score(str(reference), str(ans))
        return score, "规则兜底：按参考答案关键词命中比例给分"


def _keyword_score(reference: str, answer: str) -> float:
    """规则兜底：参考答案按逗号/顿号切关键词，看命中比例，给 0-100 分。"""
    from app.core.tokenizer import cut
    ref_words = set(w for w in cut(reference) if len(w) >= 2)
    ans_words = set(cut(answer))
    if not ref_words:
        return 50  # 参考答案无关键词时给中间分
    hit = len(ref_words & ans_words)
    ratio = hit / len(ref_words)
    return int(min(100.0, ratio * 100 + 20))  # 有一点命中就给基础分，JudgeResult.score 要求 int


def _weighted_score(dimension_scores: dict) -> float:
    """按六维权重把各维度分合成综合分（与画像 ability_index 用同一套权重）。"""
    total = 0.0
    for dim, weight in ABILITY_WEIGHTS.items():
        total += float(dimension_scores.get(dim) or 0) * weight
    return total


def _q_snapshot(q: QuestionBank) -> dict:
    """题目快照存入测评，避免后续题库改动影响已出的卷。"""
    return {"id": q.id, "dimension": q.dimension, "question_type": q.question_type,
            "content": q.content, "options": q.options, "answer": q.answer,
            "is_multi": q.is_multi, "difficulty": q.difficulty}


def ability_index_with_assessment(profile: TalentProfile) -> float | None:
    """综合能力指数：有评测记录时按 beta 合成，无则只用画像分。

    最终 = beta * 画像分 + (1 - beta) * 测评分
    两套分都用 ABILITY_WEIGHTS 合成，保证口径一致。
    """
    from app.services.profile_service import _ability_index
    profile_idx = _ability_index(profile.abilities)
    if profile.assessment_score is None:
        return profile_idx
    beta = profile.assessment_beta or 0.7
    if profile_idx is None:
        return profile.assessment_score
    return round(beta * profile_idx + (1 - beta) * profile.assessment_score, 1)
