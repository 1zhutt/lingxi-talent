"""匹配名单 Controller。"""

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agent.invite_agent import InviteAgent
from app.core.response import ok
from app.database import get_db
from app.exceptions.errors import not_found
from app.models.job import JobProfile
from app.models.match import MatchResult
from app.models.profile import TalentProfile
from app.services import match_service

router = APIRouter(prefix="/api/match-results", tags=["match"])


@router.get("", description="匹配结果名单（按岗位查询，支持通过/未通过双 Tab）。必须传 job_profile_id，passed=true/false 过滤，按 total_score 倒序。")
def list_results(db: Session = Depends(get_db), job_profile_id: int = Query(...),
                 passed: bool | None = Query(None), keyword: str | None = Query(None),
                 page: int = Query(1), page_size: int = Query(20)):
    """匹配结果名单（按岗位查询，支持通过/未通过双 Tab）。

    - 必须传 job_profile_id（必填查询参数）
    - passed=true 只看通过名单、passed=false 只看未通过、不传则全量
    - keyword 匹配候选人姓名
    - 按 total_score 倒序排列
    - 字段含 reason：一句话总结"为什么通过/未通过"
    """
    return ok(match_service.list_results(db, job_profile_id, passed, keyword, page, page_size))


@router.get("/summary", description="匹配汇总统计卡：total/passed/failed/avg_score + 6 档分数分布。")
def summary(db: Session = Depends(get_db), job_profile_id: int = Query(...)):
    """匹配汇总统计（顶部数据卡用）：

    - total / passed_count / failed_count / avg_score
    - score_distribution：6 档分布（0-39/40-59/60-69/70-79/80-89/90-100）
    """
    return ok(match_service.summary(db, job_profile_id))


@router.get("/pipeline", description="面试流程看板：按 pipeline_status 分列，仅含匹配通过的候选人。")
def pipeline(job_profile_id: int = Query(...), db: Session = Depends(get_db)):
    """面试流程看板（待筛 / 已约面 / 面试中 / 通过 / 淘汰）。"""
    return ok(match_service.pipeline_board(db, job_profile_id))


@router.get("/export", description="导出匹配名单 CSV（UTF-8 BOM，Excel 可直接打开）。passed 可选过滤通过/未通过。")
def export(job_profile_id: int = Query(...), passed: bool | None = Query(None),
           db: Session = Depends(get_db)):
    """导出匹配名单。直接返回文件流，不走统一 {code,data} 包装。"""
    content = match_service.export_csv(db, job_profile_id, passed)
    filename = f"match_results_{job_profile_id}.csv"
    return Response(content=content, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


class PipelineReq(BaseModel):
    status: str


@router.patch("/{result_id}/pipeline", description="更新候选人面试流程状态（screening/scheduled/interviewing/passed/rejected）。")
def update_pipeline(result_id: int, req: PipelineReq, db: Session = Depends(get_db)):
    """推进/调整候选人面试流程状态。"""
    return ok(match_service.set_pipeline_status(db, result_id, req.status))


@router.get("/{result_id}", description="匹配结果详情抽屉（最具价值可解释接口）：condition_detail 四步流水线明细 + job_snapshot/resume_snapshot 冻结快照。")
def detail(result_id: int, db: Session = Depends(get_db)):
    """匹配结果详情抽屉（最具价值的可解释接口）。

    返回：
    - condition_detail：四步流水线逐条明细（hard/rule/agent 三类型，每条含 item + expect + actual + hit + why）
    - job_snapshot / resume_snapshot：匹配当时的岗位条件和候选人数据冻结快照（防止后续修改影响历史结果）
    - hard_passed / hard_failed_items / rule_score / llm_score / total_score / passed / reason
    """
    return ok(match_service.result_detail(db, result_id))


@router.post("/{result_id}/invite", description="基于匹配结果 AI 生成个性化邀约话术。")
def generate_invite(result_id: int, db: Session = Depends(get_db)):
    """AI 生成个性化邀约。

    后端自动组装候选人画像 + 匹配岗位信息，无需前端传画像内容。
    """
    row = db.get(MatchResult, result_id)
    if not row:
        raise not_found("匹配结果不存在")
    profile = db.query(TalentProfile).filter(
        TalentProfile.parsed_resume_id == row.parsed_resume_id).first()
    job = db.get(JobProfile, row.job_profile_id)
    if not job:
        raise not_found("岗位不存在")

    profile_dict = {}
    if profile:
        profile_dict = {
            "candidate_name": profile.candidate_name,
            "summary": (profile.summary or "")[:200],
            "strengths": (profile.strengths or [])[:3],
            "skills": row.resume_snapshot.get("skills", []) if isinstance(row.resume_snapshot, dict) else [],
            "abilities": profile.abilities or {},
            "assessment_score": profile.assessment_score,
        }
    agent = InviteAgent()
    return ok(agent.run(job.name, profile_dict, extra=job.extra_prompt or "", ref_id=result_id))
