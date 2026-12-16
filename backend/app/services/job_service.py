"""岗位条件服务：CRUD + 业务校验（权重合计=100、枚举合法）。"""

from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.exceptions.errors import bad_request, conflict, not_found
from app.models.job import JobProfile
from app.schemas.job import JobUpsert

EDU_RANK = {"大专": 1, "本科": 2, "硕士": 3, "博士": 4}

# 由代码计算的基础维度；其余维度视为 AI 软性评估
# 设计决策：match_service 里 RULE_DIMS 与这里保持一致，三元组分档可预测
RULE_DIMS = ("技能匹配", "经验深度", "学历背景")


def validate_job(req: JobUpsert) -> None:
    """岗位条件校验（创建和更新共用）。

    硬性业务规则：score_rules 权重合计必须等于 100，这样最终得分一定落在 [0,100]，
    passing_threshold 的语义才成立（70 分通过就是 70% 权重的分）。
    """
    if not req.name.strip():
        raise bad_request("岗位名称必填")
    if not (0 <= req.passing_threshold <= 100):
        raise bad_request("合格线须在 0-100")
    if req.hard_conditions.min_education and req.hard_conditions.min_education not in EDU_RANK:
        raise bad_request("最低学历枚举不合法")
    weights = [r.weight for r in req.score_rules]
    if not weights or sum(weights) != 100:
        raise bad_request("评分规则权重合计必须为 100")


def create_job(db: Session, req: JobUpsert) -> JobProfile:
    """创建岗位条件；先校验业务规则，再拦截同名岗位。"""
    validate_job(req)
    if db.query(JobProfile).filter(JobProfile.name == req.name).first():
        raise conflict("岗位名称已存在")
    job = _to_model(req)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def update_job(db: Session, job_id: int, req: JobUpsert) -> JobProfile:
    """更新岗位条件。

    注意 status 字段不在表单内，因此复制模型属性时显式跳过，
    避免编辑岗位时把「停用」状态意外重置。
    """
    job = get_or_404(db, job_id)
    validate_job(req)
    dup = db.query(JobProfile).filter(JobProfile.name == req.name,
                                      JobProfile.id != job_id).first()
    if dup:
        raise conflict("岗位名称已存在")
    for k, v in _to_model(req).__dict__.items():
        if k not in ("_sa_instance_state", "id", "status"):
            setattr(job, k, v)
    db.commit()
    db.refresh(job)
    return job


def _to_model(req: JobUpsert) -> JobProfile:
    """把请求 DTO 转换成 ORM 实体（JSON 字段直接存 dict/list）。"""
    return JobProfile(name=req.name.strip(),
                      hard_conditions=req.hard_conditions.model_dump(),
                      score_rules=[r.model_dump() for r in req.score_rules],
                      passing_threshold=req.passing_threshold,
                      extra_prompt=req.extra_prompt)


def get_or_404(db: Session, job_id: int) -> JobProfile:
    """按主键取岗位；不存在或已软删除统一抛 404。"""
    job = db.get(JobProfile, job_id)
    if not job or job.status == "deleted":
        raise not_found("岗位不存在")
    return job


def list_jobs(db: Session, status: str | None, keyword: str | None,
              page: int, page_size: int) -> dict:
    """岗位分页列表。

    未指定 status 时默认排除已软删除的岗位；指定 active/disabled 时按状态精确过滤，
    供匹配页只挑选启用中的岗位。
    """
    q = db.query(JobProfile)
    q = q.filter(JobProfile.status == status) if status else q.filter(JobProfile.status != "deleted")
    if keyword:
        q = q.filter(JobProfile.name.like(f"%{keyword}%"))
    return paginate(q.order_by(JobProfile.id.desc()), page, page_size, mapper=_brief)


def _brief(j: JobProfile) -> dict:
    """前端列表所需的岗位精简字段（硬性条件与权重直接透出 JSON）。"""
    return {"id": j.id, "name": j.name, "hard_conditions": j.hard_conditions,
            "score_rules": j.score_rules, "passing_threshold": j.passing_threshold,
            "extra_prompt": j.extra_prompt, "status": j.status}


def set_status(db: Session, job_id: int, status: str) -> None:
    """启用/停用岗位。停用后匹配页不再默认选中，但历史匹配结果保留。"""
    job = get_or_404(db, job_id)
    job.status = status
    db.commit()
