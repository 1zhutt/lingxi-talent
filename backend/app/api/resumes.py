"""简历 Controller：只做参数校验与转发，业务在 Service 层。"""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.response import ok
from app.database import get_db
from app.exceptions.errors import bad_request, not_found
from app.services import resume_service
from app.storage.service import storage

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("/batch", description="批量上传简历文件（PDF/DOCX/TXT），自动落盘并推入解析队列。同名未删除文件会触发疑似重复需 confirm_duplicate=true 覆盖，覆盖时旧文件软删+旧任务标记 failed+物理文件删，返回 accepted/rejected/duplicates 三栏，job_profile_id 可关联目标岗位。")
def batch_upload(db: Session = Depends(get_db),
                 files: list[UploadFile] = File(...),
                 job_profile_id: int | None = Form(None),
                 confirm_duplicate: bool = Form(False)):
    """批量上传简历文件（PDF/DOCX/TXT），自动落盘并推入解析队列。

    - 同名未删除文件会触发"疑似重复"，需传 confirm_duplicate=true 才覆盖
    - 覆盖时旧文件会被软删除 + 旧解析任务标记 failed + 物理文件删除
    - 返回 accepted/rejected/duplicates 三栏，前端可逐项提示用户
    - job_profile_id 可选：上传时关联目标岗位，方便后续定向匹配
    """
    if not files:
        raise bad_request("简历文件为空")
    data = resume_service.batch_upload(db, files, job_profile_id, confirm_duplicate)
    return ok(data)


@router.get("", description="简历文件列表（不含已软删除）。status 过滤 waiting/parsing/parsed/failed，keyword 同时匹配文件名和已解析候选人姓名（双路 or 查询），按上传时间倒序。")
def list_resumes(db: Session = Depends(get_db),
                 status: str | None = Query(None),
                 keyword: str | None = Query(None),
                 page: int = Query(1), page_size: int = Query(20)):
    """简历文件列表（不含已软删除）。

    - status 过滤：waiting/parsing/parsed/failed
    - keyword 同时匹配文件名和已解析的候选人姓名（双路 or 查询）
    - 按上传时间倒序
    """
    return ok(resume_service.list_resumes(db, status, keyword, page, page_size))


@router.get("/queue", description="解析队列实时快照：各状态计数 + 活跃任务详情，前端可每 2 秒轮询实现上传后进度条效果。")
def queue_snapshot(db: Session = Depends(get_db)):
    """解析队列实时快照：waiting/parsing/parsed/failed 各状态计数 + 活跃任务详情。

    前端可每 2 秒轮询此接口，实现"上传后进度条"效果。
    """
    from app.task.queue import task_queue
    return ok(task_queue.snapshot(db))


@router.get("/{resume_id}", description="简历详情三合一：file + parsed + logs。未轮到解析时 parsed=null。")
def resume_detail(resume_id: int, db: Session = Depends(get_db)):
    """简历详情三合一：file（文件元信息）+ parsed（AI 解析结果）+ logs（解析日志近 20 条）。

    如果还未轮到解析，parsed 为 null，logs 只有 waiting 一条。
    """
    return ok(resume_service.get_resume_detail(db, resume_id))


@router.get("/{resume_id}/file", description="原始文件下载（返回 FileResponse，非 JSON）。")
def resume_file(resume_id: int, db: Session = Depends(get_db)):
    """原始文件下载（浏览器触发下载，不是 JSON 响应）。"""
    r = resume_service.get_or_404(db, resume_id)
    path = storage.abs_path(r.stored_path)
    if not path.exists():
        raise not_found("原文件不存在")
    return FileResponse(path, filename=r.filename)


@router.delete("/{resume_id}", description="软删除简历（status 置 deleted，物理文件和解析结果保留）。")
def delete_resume(resume_id: int, db: Session = Depends(get_db)):
    """软删除简历（状态置 deleted，物理文件和解析结果保留以便恢复）。"""
    resume_service.delete_resume(db, resume_id)
    return ok()
