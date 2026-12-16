"""系统 Controller：健康检查 + AI 调用留痕。"""

import httpx
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.core.pagination import paginate
from app.core.response import ok
from app.core.security import get_current_user
from app.database import get_db
from app.models.system import LLMCallLog

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health", description="服务健康检查（无需鉴权）。返回 status=ok、ai_mode(ollama/rule)、ollama_reachable 可达性。")
def health():
    """服务健康检查（无需鉴权，供容器探活）。

    - status=ok 表示 API 自身正常
    - ai_mode：当前运行模式（ollama / rule）
    - ollama_reachable：ollama 服务是否可达（rule 模式下为 null）
    """
    reachable = None
    if settings.ai_mode == "ollama":
        try:
            reachable = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=2).status_code == 200
        except Exception:
            reachable = False
    return ok({"status": "ok", "ai_mode": settings.ai_mode, "ollama_reachable": reachable})


@router.get("/llm-logs", description="LangChain Agent 调用审计日志（需鉴权）。purpose=resume_extract/profile_gen/soft_score，status=success/retried/failed，adapter=ollama/rule 可看是否降级。")
def llm_logs(db: Session = Depends(get_db), user: str = Depends(get_current_user),
             purpose: str | None = Query(None),
             status: str | None = Query(None), page: int = 1, page_size: int = 20):
    """LangChain Agent 调用审计日志（所有 AI 调用都经过 AgentRunner 写入此表）。

    - purpose 枚举：resume_extract / profile_gen / soft_score
    - status 枚举：success / retried / failed（失败后回落 rule 会被标记 failed）
    - adapter 枚举：ollama / rule（可看出是否降级）
    - 字段含 duration_ms、error_message（前 500 字）、ref_type/ref_id（可追溯到具体简历或画像）
    """
    q = db.query(LLMCallLog)
    if purpose:
        q = q.filter(LLMCallLog.purpose == purpose)
    if status:
        q = q.filter(LLMCallLog.status == status)
    return ok(paginate(q.order_by(LLMCallLog.id.desc()), page, page_size, mapper=lambda l: {
        "id": l.id, "purpose": l.purpose, "adapter": l.adapter, "model": l.model,
        "status": l.status, "duration_ms": l.duration_ms, "error_message": l.error_message,
        "ref_type": l.ref_type, "ref_id": l.ref_id,
        "created_at": l.created_at.isoformat() if l.created_at else None}))


@router.get("/llm-logs/summary", description="AI 调用监控汇总：总量、成功/失败/重试、平均耗时、适配器分布。")
def llm_log_summary(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    """LLM 调用监控汇总（顶部指标卡用）。"""
    total = db.query(func.count(LLMCallLog.id)).scalar() or 0
    by_status = dict(db.query(LLMCallLog.status, func.count(LLMCallLog.id))
                     .group_by(LLMCallLog.status).all())
    by_adapter = dict(db.query(LLMCallLog.adapter, func.count(LLMCallLog.id))
                      .group_by(LLMCallLog.adapter).all())
    avg = db.query(func.avg(LLMCallLog.duration_ms)).filter(
        LLMCallLog.duration_ms.isnot(None)).scalar()
    return ok({"total": total,
               "success": by_status.get("success", 0),
               "retried": by_status.get("retried", 0),
               "failed": by_status.get("failed", 0),
               "avg_duration_ms": round(float(avg)) if avg is not None else 0,
               "adapters": {"ollama": by_adapter.get("ollama", 0),
                            "rule": by_adapter.get("rule", 0)}})
