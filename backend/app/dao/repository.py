"""Repository 基类与通用数据访问方法。"""

from app.database import SessionLocal


class BaseRepository:
    """Repository 基类：所有数据访问经此层，业务代码不写裸 SQL。

    传入 db 时复用调用方事务；未传入则自建 session，并在 close 时释放，
    实现「谁创建谁关闭」的资源管理约定。
    """

    model = None

    def __init__(self, db=None):
        self.db = db or SessionLocal()
        self._owned = db is None

    def add(self, obj):
        """加入 session 并 flush 拿到自增主键（不提交，由上层决定事务边界）。"""
        self.db.add(obj)
        self.db.flush()
        return obj

    def get(self, pk):
        """按主键读取单条记录。"""
        return self.db.get(self.model, pk)

    def query(self):
        """返回该模型的 Query 对象，供上层继续过滤/排序/分页。"""
        return self.db.query(self.model)

    def commit(self):
        """提交当前事务。"""
        self.db.commit()

    def close(self):
        """仅关闭自己创建的 session，外部传入的连接不归本层管理。"""
        if self._owned:
            self.db.close()
