"""轻量级数据库迁移：SQLite 没有 ALTER COLUMN，且 create_all 不会给已存在的表加列。

为了不引入 Alembic，这里用"PRAGMA table_info 探测缺失列 → ALTER TABLE ADD COLUMN"的方式补齐。
只处理新增可空列或带默认值的列，不做删列/改类型。
"""

from sqlalchemy import text

from app.database import engine

# 表名 -> {列名: 列定义}，列定义用 SQLite 语法
_ALTER_RULES = {
    "talent_profiles": {
        "assessment_score": "FLOAT",
        "assessment_dimensions": "JSON",
        "assessment_beta": "FLOAT DEFAULT 0.7",
        "last_assessment_at": "DATETIME",
    },
    "match_results": {
        "pipeline_status": "VARCHAR(32) DEFAULT 'screening'",
    },
}


def run_migrations() -> None:
    """启动时调用：为已存在的表补齐新增的列。"""
    with engine.begin() as conn:
        for table, columns in _ALTER_RULES.items():
            existing = {row[1] for row in conn.execute(
                text(f"PRAGMA table_info({table})")).fetchall()}
            for col, definition in columns.items():
                if col not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {definition}"))
