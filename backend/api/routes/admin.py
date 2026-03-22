from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.core.container import get_container
from backend.core.security import get_current_user

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats")
async def admin_stats(current_user: dict = Depends(get_current_user)):
    return get_container().admin_service.get_stats()


@router.get("/logs")
async def admin_logs(
    current_user: dict = Depends(get_current_user),
    op_type: str | None = None,
    status: str | None = None,
    username: str | None = None,
    since: str | None = None,
    page: int = 1,
    page_size: int = 50,
):
    return get_container().admin_service.get_logs(
        op_type=op_type,
        status=status,
        username=username,
        since=since,
        page=page,
        page_size=page_size,
    )


@router.get("/trace/{trace_id}")
async def admin_trace(trace_id: str, current_user: dict = Depends(get_current_user)):
    return get_container().admin_service.get_trace(trace_id)


@router.get("/failures")
async def admin_failures(
    current_user: dict = Depends(get_current_user),
    stage: str | None = None,
    op_type: str | None = None,
    limit: int = 100,
):
    return get_container().admin_service.get_failures(stage=stage, op_type=op_type, limit=limit)
