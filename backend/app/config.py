from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """全局配置，来源：backend/.env"""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # 推理模式：ollama 走本地大模型，rule 表示纯规则降级（不依赖 GPU）
    ai_mode: str = "rule"  # ollama | rule
    database_url: str = "sqlite:///./data/app.db"

    # 本地 Ollama 服务与模型名；embed_model 用于画像向量与语义检索
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:7b-instruct"
    embed_model: str = "bge-m3"

    # 上传落盘目录与单文件大小上限（MB）
    upload_dir: str = "storage/uploads"
    max_upload_mb: int = 20

    # JWT 签名密钥与有效期（生产环境务必替换 secret）
    jwt_secret: str = "dev-secret-change-me"
    jwt_expire_hours: int = 24

    # 首次启动自动创建的默认 HR 账号
    admin_username: str = "hr"
    admin_password: str = "hr123456"


settings = Settings()
