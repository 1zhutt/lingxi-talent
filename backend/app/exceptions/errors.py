from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.response import fail


class BizError(Exception):
    """业务异常：code 见《接口设计》1.2 错误码表。"""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message


def not_found(message: str = "资源不存在") -> BizError:
    """404 的便捷构造器，Service 层直接 raise not_found(...)。"""
    return BizError(404, message)


def bad_request(message: str) -> BizError:
    """400：参数或业务前置条件不满足。"""
    return BizError(400, message)


def conflict(message: str) -> BizError:
    """409：唯一性冲突（同名岗位、重复上传等）。"""
    return BizError(409, message)


def register_exception_handlers(app: FastAPI) -> None:
    """统一异常出口：业务异常 HTTP 200 + 业务 code，鉴权异常保留真实 HTTP 状态。

    这样前端只需判断响应体 code，401 除外（拦截器会清 token 并跳登录）。
    """

    @app.exception_handler(BizError)
    async def _biz_error(request: Request, exc: BizError):
        return JSONResponse(status_code=200, content=fail(exc.code, exc.message))

    @app.exception_handler(HTTPException)
    async def _http_error(request: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code,
                            content=fail(exc.status_code, str(exc.detail)))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=200, content=fail(422, "参数校验失败"))

    @app.exception_handler(Exception)
    async def _unknown(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content=fail(500, "服务内部错误"))
