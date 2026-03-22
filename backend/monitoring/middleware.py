"""
监控中间件 - 记录 API 请求
"""
import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from backend.core.auth import decode_token
from backend.monitoring.logger import log_stage

# 路径到 op_type 的映射
PATH_OP_TYPE = {
    "/api/auth/login": "login",
    "/api/auth/register": "register",
    "/api/auth/me": "auth_me",
    "/api/upload": "upload",
    "/api/search": "search",
    "/api/stats": "stats",
    "/api/videos": "videos",
    "/api/export-clip": "export_clip",
    "/api/download": "download",
}


def _get_op_type(path: str) -> str:
    """根据路径获取 op_type"""
    for prefix, op in PATH_OP_TYPE.items():
        if path == prefix or path.startswith(prefix + "?"):
            return op
    if path.startswith("/api/task/"):
        return "task_status"
    if path.startswith("/api/admin/"):
        return "admin"  # 不记录 admin 请求，在 middleware 中跳过
    return "other"


def _get_user_from_request(request: Request) -> tuple:
    """从 Authorization 头解析用户信息"""
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        return None, None
    token = auth[7:]
    payload = decode_token(token)
    if not payload:
        return None, None
    return payload.get("sub"), payload.get("username")


class MonitorMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        # 跳过 admin、静态资源、docs 等
        if path.startswith("/api/admin/") or path.startswith("/assets/") or path in ("/docs", "/openapi.json", "/redoc"):
            return await call_next(request)

        if not path.startswith("/api/"):
            return await call_next(request)

        trace_id = str(uuid.uuid4())[:12]
        request.state.trace_id = trace_id
        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception as e:
            status_code = 500
            raise
        finally:
            duration_ms = int((time.perf_counter() - start) * 1000)
            user_id, username = _get_user_from_request(request)
            op_type = _get_op_type(path)
            status = "success" if 200 <= status_code < 400 else "failed"
            log_stage(
                trace_id=trace_id,
                op_type=op_type,
                stage="request",
                stage_order=0,
                status=status,
                duration_ms=duration_ms,
                message=f"{path} -> {status_code}",
                user_id=user_id,
                username=username,
                extra={"path": path, "status_code": status_code},
            )
