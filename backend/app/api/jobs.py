"""岗位条件 Controller + 匹配触发/进度 + AI JD 生成。"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agent.job_desc_agent import JobDescAgent
from app.core.response import ok
from app.database import get_db
from app.schemas.ai_gen import JobDescReq
from app.schemas.job import JobUpsert
from app.services import job_service, match_service

router = APIRouter(prefix="/api/job-profiles", tags=["jobs"])


class MatchReq(BaseModel):
    resume_ids: list[int] | None = None


class StatusReq(BaseModel):
    status: str


@router.get("", description="岗位条件列表（不含 deleted）。")
def list_jobs(db: Session = Depends(get_db), status: str | None = None,
              keyword: str | None = None, page: int = 1, page_size: int = 20):
    """岗位条件列表（不含 deleted）。"""
    return ok(job_service.list_jobs(db, status, keyword, page, page_size))


@router.post("", description="创建岗位条件。校验：岗位名称必填唯一、合格线 0-100、最低学历枚举合法、score_rules 权重合计=100。")
def create_job(req: JobUpsert, db: Session = Depends(get_db)):
    """创建岗位条件。校验规则：

    - 岗位名称必填、唯一
    - 合格线 passing_threshold 必须 0-100
    - 最低学历必须是 大专/本科/硕士/博士 之一
    - score_rules 权重合计必须等于 100（硬性业务规则，保证打分可解释）
    """
    job = job_service.create_job(db, req)
    return ok({"id": job.id})


@router.get("/{job_id}", description="岗位详情（含完整硬条件 + 评分规则 + AI 补充提示词）。")
def job_detail(job_id: int, db: Session = Depends(get_db)):
    """岗位详情（含完整硬条件 + 评分规则 + AI 补充提示词）。"""
    return ok(job_service._brief(job_service.get_or_404(db, job_id)))


@router.put("/{job_id}", description="更新岗位条件（完整覆盖所有字段，校验同创建）。")
def update_job(job_id: int, req: JobUpsert, db: Session = Depends(get_db)):
    """更新岗位条件（完整覆盖所有字段，校验同创建）。"""
    job_service.update_job(db, job_id, req)
    return ok()


@router.patch("/{job_id}/status", description="启用/停用岗位（停用后不参与新匹配，但历史结果保留）。")
def job_status(job_id: int, req: StatusReq, db: Session = Depends(get_db)):
    """启用/停用岗位（停用后不参与新匹配，但历史结果保留）。"""
    job_service.set_status(db, job_id, req.status)
    return ok()


@router.delete("/{job_id}", description="软删除岗位（status 置 deleted，保留历史匹配结果）。")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    """软删除岗位（status → deleted，保留历史匹配结果）。"""
    job_service.set_status(db, job_id, "deleted")
    return ok()


@router.post("/{job_id}/match", description="触发批量匹配（异步立即返回 task_id）。默认全量也可传 resume_ids 定向，后台线程单人失败不阻断，可重复触发覆盖结果。")
def trigger_match(job_id: int, req: MatchReq, db: Session = Depends(get_db)):
    """触发批量匹配（异步，立即返回 task_id）。

    - 默认对该岗位下所有有效简历跑匹配；也可传 resume_ids 定向匹配
    - 后台独立线程执行，单人失败不阻断批量（各自 rollback）
    - 匹配结果按 (job_id, resume_id) UNIQUE 约束覆盖写入，可重复触发
    - 查询进度用 GET /api/job-profiles/{job_id}/match-status
    - 查看结果用 GET /api/match-results?job_profile_id={id}
    """
    task_id = match_service.trigger_match(db, job_id, req.resume_ids)
    return ok({"task_id": task_id})


@router.post("/generate-jd", description="根据岗位名+补充要求 AI 反向生成结构化 JD（职责/要求/加分/成长）。")
def generate_jd(req: JobDescReq, db: Session = Depends(get_db)):
    """AI 反向生成结构化 JD。

    如果传了 job_id 则自动读取岗位名和 extra_prompt；否则用请求体里的字段。
    """
    agent = JobDescAgent()
    return ok(agent.run(req.job_name or "", extra=req.extra_context or ""))


@router.post("/{job_id}/generate-jd", description="基于已有岗位条件 AI 反向生成结构化 JD。")
def generate_jd_for_job(job_id: int, db: Session = Depends(get_db)):
    """基于已有岗位条件生成结构化 JD。"""
    job = job_service.get_or_404(db, job_id)
    agent = JobDescAgent()
    return ok(agent.run(job.name, extra=job.extra_prompt or "", ref_id=job.id))


@router.get("/{job_id}/match-status", description="查询最近一次匹配任务进度（status+total+done+failed），前端轮询此接口。")
def match_status(job_id: int, db: Session = Depends(get_db)):
    """查询最近一次匹配任务进度（status + total + done + failed）。

    前端轮询此接口，匹配完成后跳转到匹配结果页。
    """
    return ok(match_service.task_status(db, job_id))
