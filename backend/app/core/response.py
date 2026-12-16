"""统一响应体封装：所有接口都返回 {code, message, data} 三段结构。"""

from typing import Any


def ok(data: Any = None, message: str = "success") -> dict:
    """成功响应（code=0），前端 axios 拦截器据此拆包 data。"""
    return {"code": 0, "message": message, "data": data}


def fail(code: int, message: str) -> dict:
    """失败响应（code 为业务错误码，与 HTTP 状态码可分离）。"""
    return {"code": code, "message": message, "data": None}
