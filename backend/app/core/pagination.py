from typing import Callable


def paginate(query, page: int = 1, page_size: int = 20, mapper: Callable = lambda x: x) -> dict:
    """对 SQLAlchemy Query 分页，返回统一结构 {items,total,page,page_size}。

    page 下限 1、page_size 限制在 1-100，防止前端传入 0 或超大页导致全表扫描。
    mapper 用于把 ORM 实体转换成可 JSON 序列化的精简 dict。
    """
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"items": [mapper(i) for i in items], "total": total, "page": page, "page_size": page_size}
