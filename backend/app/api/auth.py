"""认证 Controller。"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.response import ok
from app.core.security import create_token, verify_password
from app.database import get_db
from app.exceptions.errors import bad_request
from app.models.system import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginReq(BaseModel):
    username: str
    password: str


@router.post("/login", description="HR 登录（JWT 令牌，24 小时有效期）。默认账号 hr/hr123456 首次启动自动创建，密码 bcrypt 哈希存储不回传明文，业务路由通过 Depends(get_current_user) 统一鉴权。")
def login(req: LoginReq, db: Session = Depends(get_db)):
    """HR 登录（JWT 令牌，24 小时有效期）。

    - 默认账号：hr / hr123456（首次启动由 seed_basic 自动创建）
    - 密码 bcrypt 哈希存储，不回传明文
    - 返回 token + user（仅 username/real_name，不含敏感字段）
    - 业务路由通过 Depends(get_current_user) 统一鉴权，swagger 页右上角 Authorize 按钮填入 Bearer {token}
    """
    user = db.query(User).filter(User.username == req.username,
                                 User.status == "active").first()
    if not user or not verify_password(req.password, user.password_hash):
        raise bad_request("账号或密码错误")
    return ok({"token": create_token(user.username),
               "user": {"username": user.username, "real_name": user.real_name}})
