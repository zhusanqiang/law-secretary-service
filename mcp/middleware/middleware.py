# middleware.py - 中间件
import time
import json
from typing import Callable
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from sqlalchemy.orm import Session
from mcp.database import get_db
from mcp.models.database import UsageLog, Tenant
from mcp.auth.auth import rate_limiter
from mcp.tenant.service import TenantService

class TenantMiddleware(BaseHTTPMiddleware):
    """租户识别中间件"""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # 获取请求头中的租户信息
        tenant_id = request.headers.get("X-Tenant-ID")
        api_key = request.headers.get("X-API-Key")
        api_secret = request.headers.get("X-API-Secret")

        # 验证租户（如果有提供凭证）
        if api_key and api_secret:
            db = next(get_db())
            try:
                from mcp.auth.auth import TenantAuth
                tenant = TenantAuth.authenticate_tenant(db, api_key, api_secret)
                if tenant:
                    request.state.tenant = tenant
                    request.state.tenant_id = tenant.tenant_id
                else:
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={"detail": "无效的API凭证"}
                    )
            finally:
                db.close()
        elif tenant_id:
            # 如果只有tenant_id，验证租户是否存在且活跃
            db = next(get_db())
            try:
                tenant = db.query(Tenant).filter(
                    Tenant.tenant_id == tenant_id,
                    Tenant.is_active == True
                ).first()
                if tenant:
                    request.state.tenant = tenant
                    request.state.tenant_id = tenant_id
                else:
                    return JSONResponse(
                        status_code=status.HTTP_404_NOT_FOUND,
                        content={"detail": "租户不存在"}
                    )
            finally:
                db.close()

        # 继续处理请求
        response = await call_next(request)

        return response

class LoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()

        # 获取请求大小
        request_size = 0
        if hasattr(request, 'body'):
            request_size = len(await request.body())

        # 处理请求
        response = await call_next(request)

        # 计算处理时间
        process_time = time.time() - start_time
        process_time_ms = int(process_time * 1000)

        # 获取响应大小
        response_size = 0
        if hasattr(response, 'body'):
            response_size = len(response.body)

        # 记录日志
        tenant_id = getattr(request.state, 'tenant_id', None)
        if tenant_id:
            db = next(get_db())
            try:
                log = UsageLog(
                    tenant_id=tenant_id,
                    endpoint=str(request.url.path),
                    method=request.method,
                    request_size=request_size,
                    response_size=response_size,
                    status_code=response.status_code,
                    processing_time_ms=process_time_ms,
                    extra_metadata={
                        "user_agent": request.headers.get("user-agent"),
                        "remote_addr": request.client.host if request.client else None
                    }
                )
                db.add(log)
                db.commit()
            except Exception as e:
                # 日志记录失败不影响主流程
                print(f"日志记录失败: {e}")
            finally:
                db.close()

        # 更新租户使用计数
        if tenant_id and 200 <= response.status_code < 300:
            db = next(get_db())
            try:
                tenant_service = TenantService(db)
                tenant_service.update_usage(tenant_id)
            except Exception as e:
                print(f"更新使用计数失败: {e}")
            finally:
                db.close()

        # 添加处理时间到响应头
        response.headers["X-Process-Time"] = str(process_time)

        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """速率限制中间件"""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        tenant_id = getattr(request.state, 'tenant_id', None)

        if tenant_id:
            # 获取租户的速率限制
            db = next(get_db())
            try:
                tenant = db.query(Tenant).filter(Tenant.tenant_id == tenant_id).first()
                if tenant:
                    limit = tenant.settings.get("max_requests_per_minute", 100)
                    if not rate_limiter.is_allowed(tenant_id, limit, 60):
                        return JSONResponse(
                            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                            content={
                                "detail": "请求频率超过限制",
                                "limit": limit,
                                "window": 60
                            }
                        )
            finally:
                db.close()

        return await call_next(request)

class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """统一错误处理中间件"""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)
        except HTTPException as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail, "status_code": e.status_code}
            )
        except Exception as e:
            # 记录未处理的错误
            print(f"未处理的错误: {e}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "内部服务器错误", "status_code": 500}
            )

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """安全头中间件"""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # 添加安全头
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # 对于API响应，禁用缓存
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

        return response