"""语义检索：问题 → 向量 → 与全库画像向量余弦 Top-K（轻量替代 Milvus）。"""

import numpy as np
from sqlalchemy.orm import Session

from app.agent.llm import get_embeddings
from app.core.tokenizer import cut
from app.models.profile import TalentProfile

# 关键词命中的最大加分：只作为"词面证据"补充语义相似度，权重不能盖过向量分
KEYWORD_BONUS = 0.05


def search(db: Session, query: str, top_k: int = 10) -> list[dict]:
    """语义检索：query → 向量 → 与全库画像向量余弦相似度排序。

    设计决策：
    - 单机轻量方案（numpy 余弦），不需要 Milvus/Chroma 这类向量数据库
    - 只查 embedding 非空的画像，HashEmbeddings 降级模式也能搜（哈希向量仍有区分度）
    - 1e-9 是防止零向量除零的 epsilon
    - 排序分 = 余弦相似度 + 关键词命中率 × 0.05：
      向量看"整体像不像"，关键词命中保证用户明确提到的词（如"微调"）不被漏掉
    - 最终分 < 0.15 硬阈值：无意义匹配不硬凑
    """
    profiles = db.query(TalentProfile).filter(
        TalentProfile.status == "active",
        TalentProfile.embedding.isnot(None)).all()
    query = (query or "").strip()
    if not profiles or not query:
        return []

    query_terms = set(cut(query))
    qv = np.array(get_embeddings().embed_query(query), dtype=np.float64)
    scores = []
    for p in profiles:
        v = np.array(p.embedding, dtype=np.float64)
        if v.shape != qv.shape:
            continue
        # 余弦相似度 = dot(a,b) / (|a|*|b|)，1.0=完全相同，0.0=正交
        sim = float(qv @ v / (np.linalg.norm(qv) * np.linalg.norm(v) + 1e-9))
        profile_terms = set(cut(
            f"{p.candidate_name or ''} {p.profile_title or ''} {p.summary or ''}"))
        matched = query_terms & profile_terms
        hit = len(matched) / len(query_terms) if query_terms else 0.0
        scores.append((sim + KEYWORD_BONUS * hit, matched, p))
    scores.sort(key=lambda x: x[0], reverse=True)

    out = []
    for score, matched, p in scores[:top_k]:
        if score < 0.15:  # 相似度过低不硬凑
            continue
        # 命中词前置，让"为什么匹配"一眼可见
        prefix = f"命中关键词：{'、'.join(sorted(matched)[:4])}。" if matched else ""
        out.append({"profile_id": p.id, "candidate_name": p.candidate_name,
                    "profile_title": p.profile_title, "tag_ids": p.tag_ids,
                    "similarity": round(score, 3),
                    "hit_reason": prefix + (p.summary or "")[:60]})
    return out
