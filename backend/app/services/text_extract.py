"""文本提取：pdf/docx/txt → 纯文本。"""

import io
from pathlib import Path

from app.storage.service import storage


def extract_text(stored_path: str, filename: str = "") -> str:
    """按扩展名选择解析器：PDF 逐页取文本，DOCX 额外拼接表格单元格，TXT 猜编码。"""
    ext = Path(stored_path).suffix.lower()
    data = storage.read_bytes(stored_path)
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if ext == ".docx":
        # 简历常用表格排版，段落之外必须把表格内容一并取出
        import docx
        doc = docx.Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" ".join(c.text for c in row.cells))
        return "\n".join(parts)
    # txt：尝试常见编码
    for enc in ("utf-8", "gbk", "utf-16"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")
