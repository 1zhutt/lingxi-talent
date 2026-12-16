import uuid
from datetime import datetime
from pathlib import Path

from app.config import BASE_DIR, settings
from app.exceptions.errors import bad_request

ALLOWED_EXT = {".pdf", ".docx", ".txt"}


class StorageService:
    """本地磁盘存储（架构设计：替代 MinIO，接口化以便替换）。"""

    def __init__(self):
        self.root = BASE_DIR / settings.upload_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, data: bytes) -> str:
        """校验格式与大小后落盘，返回相对路径（按月分目录 + UUID 防重名）。"""
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXT:
            raise bad_request(f"不支持的格式: {ext or '未知'}")
        if len(data) > settings.max_upload_mb * 1024 * 1024:
            raise bad_request(f"文件超过 {settings.max_upload_mb}MB 上限")
        rel = f"{datetime.now():%Y/%m}/{uuid.uuid4().hex}{ext}"
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return f"{settings.upload_dir}/{rel}"

    def abs_path(self, stored_path: str) -> Path:
        """相对路径 → 绝对路径（所有读写都必须经此转换）。"""
        return BASE_DIR / stored_path

    def read_bytes(self, stored_path: str) -> bytes:
        """读取原始文件字节（解析器用内存流处理，不落临时文件）。"""
        return self.abs_path(stored_path).read_bytes()

    def delete(self, stored_path: str) -> None:
        """删除物理文件；文件已不存在时静默跳过（幂等）。"""
        p = self.abs_path(stored_path)
        if p.exists():
            p.unlink()


storage = StorageService()
