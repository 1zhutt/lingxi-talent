"""简单 JWT 鉴权（MVP：单角色，无 RBAC）。"""

import datetime

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import settings

bearer = HTTPBearer(auto_error=False)


def hash_password(raw: str) -> str:
    """bcrypt 哈希明文密码（每次随机盐，同一密码两次结果不同）。"""
    return bcrypt.hashpw(raw.encode(), bcrypt.gensalt()).decode()


def verify_password(raw: str, hashed: str) -> bool:
    """常量时间校验密码；哈希格式非法时按验证失败处理。"""
    try:
        return bcrypt.checkpw(raw.encode(), hashed.encode())
    except ValueError:
        return False


def create_token(username: str) -> str:
    """签发 HS256 JWT，sub 存用户名，有效期取配置（默认 24 小时）。"""
    payload = {"sub": username,
               "exp": datetime.datetime.utcnow()
               + datetime.timedelta(hours=settings.jwt_expire_hours)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def get_current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    """FastAPI 鉴权依赖：校验 Bearer token 并返回当前用户名。"""
    if cred is None:
        raise HTTPException(status_code=401, detail="未登录或令牌缺失")
    try:
        return jwt.decode(cred.credentials, settings.jwt_secret, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="令牌失效")
