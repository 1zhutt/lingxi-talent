"""应用入口：装配路由、建表、灌种子、启动任务队列。"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import assessment, auth, jobs, match, profiles, queue as queue_api, resumes, system
from app.config import settings
from app.core.security import get_current_user, hash_password
from app.core.migration import run_migrations
from app.database import Base, SessionLocal, engine
from app.exceptions.errors import register_exception_handlers
import app.models  # noqa: 注册全部 ORM

auth_dep = [Depends(get_current_user)]  # 业务路由统一鉴权（auth/health 除外）


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：建表 → 灌种子数据 → 启动解析队列；关闭时优雅停止队列。"""
    from app.task.queue import task_queue
    Base.metadata.create_all(engine)
    run_migrations()  # 给已存在的表补齐新增列（SQLite 不支持 create_all 加列）
    _seed_basic()
    _warm_tokenizer()
    await task_queue.start()
    yield
    await task_queue.stop()


def _seed_basic() -> None:
    """首次启动创建默认 HR 账号，并执行幂等的种子数据初始化。"""
    from seed.seed_basic import seed_basic
    from seed.seed_questions import seed_questions
    db = SessionLocal()
    try:
        from app.models.system import User
        if not db.query(User).filter(User.username == settings.admin_username).first():
            db.add(User(username=settings.admin_username, real_name="HR 演示账号",
                        password_hash=hash_password(settings.admin_password)))
            db.commit()
        seed_basic(db)
        seed_questions(db)
    finally:
        db.close()


def _warm_tokenizer() -> None:
    """用标签名与已解析技能名预热 jieba 词典，避免"大模型""微服务架构"被切碎。"""
    from app.core.tokenizer import add_terms
    from app.models.profile import TalentTag
    from app.models.resume import ParsedResume
    db = SessionLocal()
    try:
        words = [t.name for t in db.query(TalentTag).all()]
        for p in db.query(ParsedResume).all():
            words.extend(p.skills or [])
        add_terms(words)
    except Exception as e:  # 预热失败不影响主流程
        print(f"[tokenizer] warmup skipped: {e}")
    finally:
        db.close()


app = FastAPI(title="AI 简历筛选与人才匹配平台", version="0.2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(system.router)
app.include_router(resumes.router, dependencies=auth_dep)
app.include_router(queue_api.router, dependencies=auth_dep)
app.include_router(profiles.router, dependencies=auth_dep)
app.include_router(profiles.tags_router, dependencies=auth_dep)
app.include_router(jobs.router, dependencies=auth_dep)
app.include_router(match.router, dependencies=auth_dep)
app.include_router(assessment.router, dependencies=auth_dep)
