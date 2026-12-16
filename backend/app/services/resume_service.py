"""简历上传/管理服务（Service 层，业务规则唯一归属地）。"""

from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.exceptions.errors import bad_request, conflict, not_found
from app.models.resume import ParsedResume, ParseLog, ParseTask, ResumeFile
from app.schemas.resume import ResumeFields
from app.storage.service import storage

ALLOWED_EXT = {".pdf", ".docx", ".txt"}
MAX_CONTENT_CHARS = 30000


def batch_upload(db: Session, files: list, job_profile_id: int | None,
                 confirm_duplicate: bool = False) -> dict:
    """批量上传：校验→落盘→建 resume_files(waiting)+parse_tasks。"""
    accepted, rejected, duplicates = 0, [], []
    for f in files:
        name = f.filename or ""
        ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
        if ext not in ALLOWED_EXT:
            rejected.append({"filename": name, "reason": f"不支持的格式: {ext or '未知'}"})
            continue
        data = f.file.read()
        # 同名未删除文件 → 疑似重复
        exist = db.query(ResumeFile).filter(
            ResumeFile.filename == name, ResumeFile.status != "deleted").first()
        if exist and not confirm_duplicate:
            duplicates.append({"filename": name, "exist_resume_id": exist.id})
            continue
        if exist and confirm_duplicate:
            exist.status = "deleted"
            db.query(ParseTask).filter(ParseTask.resume_id == exist.id,
                                       ParseTask.status.in_(["waiting", "parsing"])
                                       ).update({"status": "failed"})
            storage.delete(exist.stored_path)
        try:
            stored = storage.save(name, data)
        except Exception as e:  # 大小/格式校验在 storage 内抛出
            rejected.append({"filename": name, "reason": str(e)})
            continue
        rf = ResumeFile(filename=name, stored_path=stored, content_type=f.content_type,
                        size_bytes=len(data), job_profile_id=job_profile_id, status="waiting")
        db.add(rf)
        db.flush()
        db.add(ParseTask(resume_id=rf.id, status="waiting"))
        accepted += 1
    db.commit()
    return {"accepted": accepted, "rejected": rejected, "duplicates": duplicates}


def list_resumes(db: Session, status: str | None, keyword: str | None,
                 page: int, page_size: int) -> dict:
    """简历文件列表查询。

    keyword 双路查询：同时匹配 ResumeFile.filename 和已解析的 ParsedResume.name（or 语义），
    让用户搜候选人姓名也能定位到原始文件。
    """
    q = db.query(ResumeFile).filter(ResumeFile.status != "deleted")
    if status:
        q = q.filter(ResumeFile.status == status)
    if keyword:
        ids = [r.resume_id for r in db.query(ParsedResume).filter(
            ParsedResume.name.like(f"%{keyword}%")).all()]
        cond1 = ResumeFile.filename.like(f"%{keyword}%")
        if ids:
            q = q.filter((cond1) | (ResumeFile.id.in_(ids)))
        else:
            q = q.filter(cond1)
    q = q.order_by(ResumeFile.id.desc())
    page = paginate(q, page, page_size, mapper=_file_brief)
    # 列表里给"已解析"的简历补上疑似重复标记（同电话/邮箱），HR 一眼能看到
    parsed_map = {p.resume_id: p for p in db.query(ParsedResume).filter(
        ParsedResume.resume_id.in_([i["id"] for i in page["items"]])).all()}
    for item in page["items"]:
        item["duplicate_of"] = _duplicate_of_id(db, parsed_map.get(item["id"]))
    return page


def _file_brief(r: ResumeFile) -> dict:
    """列表/详情共用的文件元信息。"""
    return {"id": r.id, "filename": r.filename, "status": r.status,
            "size_bytes": r.size_bytes, "job_profile_id": r.job_profile_id,
            "error_message": r.error_message, "attempts": r.attempts,
            "created_at": r.created_at.isoformat() if r.created_at else None}


def get_resume_detail(db: Session, resume_id: int) -> dict:
    """简历详情四合一：文件元信息 + AI 解析结果 + 最近 20 条解析日志 + 画像关联。

    profile 字段用于让前端判断"解析成功但画像缺失"，并提供补生成入口。
    """
    r = db.get(ResumeFile, resume_id)
    if not r or r.status == "deleted":
        raise not_found("简历不存在")
    parsed = db.query(ParsedResume).filter(ParsedResume.resume_id == resume_id).first()
    logs = db.query(ParseLog).filter(ParseLog.resume_id == resume_id).order_by(
        ParseLog.id.desc()).limit(20).all()
    profile = None
    if parsed:
        from app.models.profile import TalentProfile
        p = db.query(TalentProfile).filter(
            TalentProfile.parsed_resume_id == parsed.id,
            TalentProfile.status == "active").first()
        if p:
            profile = {"id": p.id, "candidate_name": p.candidate_name}
    return {
        "file": _file_brief(r),
        "parsed": _parsed_detail(parsed) if parsed else None,
        "duplicate_of": _duplicate_of_id(db, parsed),
        "profile": profile,
        "logs": [{"id": l.id, "status": l.status, "message": l.message,
                  "duration_ms": l.duration_ms,
                  "created_at": l.created_at.isoformat() if l.created_at else None} for l in logs],
    }


def _parsed_detail(p: ParsedResume) -> dict:
    return {"id": p.id, "name": p.name, "phone": p.phone, "email": p.email,
            "gender": p.gender, "age": p.age, "education": p.education, "major": p.major,
            "skills": p.skills, "years_experience": p.years_experience,
            "strengths": p.strengths,
            "resume_content": (p.resume_content or "")[:MAX_CONTENT_CHARS]}


def get_or_404(db: Session, resume_id: int) -> ResumeFile:
    r = db.get(ResumeFile, resume_id)
    if not r or r.status == "deleted":
        raise not_found("简历不存在")
    return r


def delete_resume(db: Session, resume_id: int) -> None:
    """软删除简历，并同步停用其画像，避免人才画像页出现"幽灵"画像。"""
    r = get_or_404(db, resume_id)
    r.status = "deleted"
    parsed = db.query(ParsedResume).filter(ParsedResume.resume_id == resume_id).first()
    if parsed:
        from app.models.profile import TalentProfile
        db.query(TalentProfile).filter(
            TalentProfile.parsed_resume_id == parsed.id,
            TalentProfile.status == "active").update({"status": "deleted"})
    db.commit()


def find_duplicate_contacts(db: Session, fields: ResumeFields, exclude_resume_id: int) -> int | None:
    """解析后查重：同电话或同邮箱返回已存在的 resume_id。"""
    if not (fields.phone or fields.email):
        return None
    q = db.query(ParsedResume).filter(ParsedResume.resume_id != exclude_resume_id)
    if fields.phone:
        q = q.filter(ParsedResume.phone == fields.phone)
    elif fields.email:
        q = q.filter(ParsedResume.email == fields.email)
    hit = q.first()
    return hit.resume_id if hit else None


def _duplicate_of_id(db: Session, parsed: ParsedResume | None) -> int | None:
    """给已解析简历查同电话/邮箱的另一份简历 id，供列表/详情标记"疑似重复"。"""
    if not parsed or not (parsed.phone or parsed.email):
        return None
    q = db.query(ParsedResume).filter(ParsedResume.resume_id != parsed.resume_id)
    if parsed.phone:
        q = q.filter(ParsedResume.phone == parsed.phone)
    elif parsed.email:
        q = q.filter(ParsedResume.email == parsed.email)
    hit = q.first()
    return hit.resume_id if hit else None
