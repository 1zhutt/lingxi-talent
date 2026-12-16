"""画像与标签 Controller。"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.core.response import ok
from app.core.tokenizer import add_terms
from app.database import get_db
from app.exceptions.errors import bad_request, not_found
from app.models.profile import TalentTag
from app.services import profile_service, search_service

router = APIRouter(prefix="/api/profiles", tags=["profiles"])
tags_router = APIRouter(prefix="/api/tags", tags=["tags"])


class SearchReq(BaseModel):
    query: str
    top_k: int = 10


@router.get("", description="人才画像列表（只含 status=active）。keyword 匹配姓名；tag_ids 支持多选（逗号分隔，命中任一标签即可）。")
def list_profiles(db: Session = Depends(get_db),
                  tag_ids: str | None = Query(None, description="多选标签 id，如 1,3,5"),
                  keyword: str | None = Query(None),
                  page: int = Query(1), page_size: int = Query(20)):
    """人才画像列表（只含 status=active）。

    - keyword 匹配候选人姓名
    - tag_ids 为多选标签过滤（OR 语义），逗号分隔
    - 标签过滤是**内存过滤**（JSON 数组字段，SQL 层不方便），total 为筛选后的真实总数
    - has_embedding=true 说明已写入向量，可参与语义搜索
    """
    ids = None
    if tag_ids:
        try:
            ids = [int(x) for x in tag_ids.split(",") if x.strip().isdigit()]
        except ValueError:
            raise bad_request("tag_ids 必须是逗号分隔的整数")
    return ok(profile_service.list_profiles(db, ids, keyword, page, page_size))


@router.post("/search", description="语义搜索：自然语言找人才。query→bge-m3 向量→numpy 余弦 Top-K，similarity<0.15 丢弃。")
def search(req: SearchReq, db: Session = Depends(get_db)):
    """语义搜索：用自然语言描述找人才（如"懂大模型微调、有金融背景"）。

    - 内部流程：query → bge-m3 向量 → numpy 与全库画像向量余弦相似度 → Top-K
    - similarity < 0.15 自动丢弃，避免硬凑
    - 返回 hit_reason：画像 summary 前 60 字，方便前端快速展示"为什么匹配"
    - 轻量实现：单机 numpy 余弦，无需 Milvus/Chroma
    """
    return ok(search_service.search(db, req.query, req.top_k))


class InterpretReq(BaseModel):
    profile_ids: list[int]


@router.post("/interpret", description="AI 解读六维能力雷达：单人或 2-4 人对比，返回整体解读、优势、短板、面试追问与对比建议。")
def interpret(req: InterpretReq, db: Session = Depends(get_db)):
    """AI 解读雷达图（单人/多人对比），LLM 不可用时走规则模板。"""
    return ok(profile_service.interpret_profiles(db, req.profile_ids))


@router.get("/{profile_id}/archive", description="候选人 360° 档案：聚合画像、简历快照、所有匹配记录、测评记录与时间线。")
def profile_archive(profile_id: int, db: Session = Depends(get_db)):
    """候选人 360° 档案。

    把分散在不同表的信息聚合到一张卡片：画像基本信息 + 简历快照 + 所有岗位匹配记录 +
    所有智能测评记录 + 按时间倒序排列的时间线事件。
    """
    return ok(profile_service.profile_archive(db, profile_id))


@router.get("/{profile_id}", description="画像详情（含雷达能力 6 维度 + 优势/劣势 + 推荐语 + 标签完整信息）。")
def detail(profile_id: int, db: Session = Depends(get_db)):
    """画像详情（含雷达能力 6 维度 + 优势/劣势 + 推荐语 + 标签完整信息）。"""
    return ok(profile_service.profile_detail(db, profile_id))


@router.post("/generate/{parsed_resume_id}", description="按解析记录补生成画像：用于解析成功但画像缺失/生成失败的补救。")
def generate_by_parsed(parsed_resume_id: int, db: Session = Depends(get_db)):
    """按解析记录 id 生成画像（自动创建或覆盖）。

    与 /{profile_id}/regenerate 的区别：这条入口不要求画像已存在，
    专门解决"简历解析成功、但画像因 AI 超时/失败没有落库"的情况。
    """
    p = profile_service.generate_for_parsed(db, parsed_resume_id)
    return ok({"profile_id": p.id, "candidate_name": p.candidate_name})


@router.post("/{profile_id}/regenerate", description="手动触发重新生成画像（重新调 AI + 重算向量），用于 AI 切换或画像质量修复。")
def regenerate(profile_id: int, db: Session = Depends(get_db)):
    """手动触发重新生成画像（重新调 AI + 重算向量）。

    用于 AI 降级回 rule 模式后切回 ollama、或画像质量不满意时修复。
    """
    p = profile_service.profile_detail(db, profile_id)
    profile_service.generate_for_parsed(db, p["parsed_resume_id"])
    return ok({"regenerated": True})


# ---- 标签库 ----

class TagUpsert(BaseModel):
    name: str
    category: str = ""
    description: str = ""


@tags_router.get("", description="受控标签库列表（画像打标只能从此库选，保证 tag_ids 引用合法）。category/status 可过滤。")
def list_tags(db: Session = Depends(get_db), category: str | None = Query(None),
              status: str | None = Query(None)):
    """受控标签库列表（画像打标只能从此库选，保证 tag_ids 引用合法）。

    - category/status 可过滤，默认取全部
    - 每次画像生成时，ProfileAgent 会把数据库中 active 的标签名作为白名单传入提示词
    """
    q = db.query(TalentTag)
    if category:
        q = q.filter(TalentTag.category == category)
    if status:
        q = q.filter(TalentTag.status == status)
    return ok(paginate(q.order_by(TalentTag.id), 1, 100, mapper=lambda t: {
        "id": t.id, "name": t.name, "category": t.category,
        "description": t.description, "status": t.status}))


@tags_router.post("", description="创建新标签（重复校验 + 非空校验）。")
def create_tag(req: TagUpsert, db: Session = Depends(get_db)):
    """创建新标签（重复校验 + 非空校验）。"""
    if not req.name.strip():
        raise bad_request("标签名必填")
    if db.query(TalentTag).filter(TalentTag.name == req.name).first():
        raise bad_request("标签已存在")
    t = TalentTag(name=req.name.strip(), category=req.category, description=req.description)
    db.add(t)
    db.commit()
    db.refresh(t)
    add_terms([t.name])  # 新标签立即进入分词词典，保证后续检索/匹配切词一致
    return ok({"id": t.id})


@tags_router.put("/{tag_id}", description="更新标签名/分类/描述。")
def update_tag(tag_id: int, req: TagUpsert, db: Session = Depends(get_db)):
    """更新标签名/分类/描述。"""
    t = db.get(TalentTag, tag_id)
    if not t:
        raise not_found("标签不存在")
    t.name, t.category, t.description = req.name.strip(), req.category, req.description
    db.commit()
    add_terms([t.name])
    return ok()


class StatusReq(BaseModel):
    status: str


@tags_router.patch("/{tag_id}/status", description="启用/停用标签（停用后不参与画像白名单，但历史 tag_ids 不受影响）。")
def tag_status(tag_id: int, req: StatusReq, db: Session = Depends(get_db)):
    """启用/停用标签（停用后不参与画像白名单，但历史 tag_ids 引用不受影响）。"""
    t = db.get(TalentTag, tag_id)
    if not t:
        raise not_found("标签不存在")
    if req.status not in ("active", "disabled"):
        raise bad_request("状态只能是 active/disabled")
    t.status = req.status
    db.commit()
    return ok({"status": t.status})
