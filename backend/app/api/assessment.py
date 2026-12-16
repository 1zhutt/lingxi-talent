"""智能测评 API：题库管理 + 测评会话。"""

from fastapi import APIRouter, Depends, Query

from app.core.response import ok
from app.database import get_db
from app.schemas.assessment import AssessmentSubmit, QuestionIn
from app.services import assessment_service

# 鉴权在 main.py 注册路由时统一注入（auth_dep），这里不重复加
router = APIRouter(prefix="/api")


# ---------- 题库 ----------

@router.get("/questions", description="题库列表（可按维度/题型筛选）")
def list_questions(db=Depends(get_db),
                   dimension: str | None = Query(None),
                   question_type: str | None = Query(None),
                   page: int = 1, page_size: int = 50):
    return ok(assessment_service.list_questions(db, dimension, question_type, page, page_size))


@router.post("/questions", description="新增题目")
def create_question(payload: QuestionIn, db=Depends(get_db)):
    q = assessment_service.create_question(db, payload)
    return ok({"id": q.id})


@router.put("/questions/{qid}", description="更新题目")
def update_question(qid: int, payload: QuestionIn, db=Depends(get_db)):
    assessment_service.update_question(db, qid, payload)
    return ok({"id": qid})


@router.delete("/questions/{qid}", description="停用题目（软删除）")
def delete_question(qid: int, db=Depends(get_db)):
    assessment_service.delete_question(db, qid)
    return ok({"id": qid})


# ---------- 测评 ----------

@router.post("/profiles/{profile_id}/assessments", description="为画像发起测评（组卷）")
def create_assessment(profile_id: int,
                      dimensions: str | None = Query(None, description="逗号分隔的维度，默认全部六维"),
                      per_dimension: int = Query(2, ge=1, le=5),
                      beta: float = Query(0.7, ge=0.0, le=1.0),
                      job_id: int | None = Query(None),
                      db=Depends(get_db)):
    dims = None
    if dimensions:
        dims = [x.strip() for x in dimensions.split(",") if x.strip()]
    asm = assessment_service.create_assessment(db, profile_id, dims, per_dimension, beta, job_id)
    return ok({"id": asm.id, "profile_id": asm.profile_id, "questions": asm.questions,
               "status": asm.status})


@router.get("/assessments/{asm_id}", description="查看测评（含题目/作答/得分明细）")
def get_assessment(asm_id: int, db=Depends(get_db)):
    asm = assessment_service.get_assessment(db, asm_id)
    return ok({"id": asm.id, "profile_id": asm.profile_id, "questions": asm.questions,
               "answers": asm.answers, "question_scores": asm.question_scores,
               "dimension_scores": asm.dimension_scores, "total_score": asm.total_score,
               "beta": asm.beta, "status": asm.status,
               "started_at": asm.started_at.isoformat() if asm.started_at else None,
               "finished_at": asm.finished_at.isoformat() if asm.finished_at else None})


@router.post("/assessments/{asm_id}/submit", description="提交答案并评分（完成测评）")
def submit_answers(asm_id: int, payload: AssessmentSubmit, db=Depends(get_db)):
    asm = assessment_service.submit_answers(db, asm_id, payload.answers)
    return ok({"id": asm.id, "dimension_scores": asm.dimension_scores,
               "total_score": asm.total_score, "status": asm.status,
               "finished_at": asm.finished_at.isoformat() if asm.finished_at else None})
