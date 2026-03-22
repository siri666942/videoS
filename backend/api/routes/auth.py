from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request

from backend.api.schemas import TokenResponse, UserCreate, UserLogin
from backend.core.container import get_container
from backend.core.security import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
async def register(request: Request, data: UserCreate):
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4())[:12])
    return get_container().auth_service.register(data.username, data.password, trace_id=trace_id)


@router.post("/login", response_model=TokenResponse)
async def login(request: Request, data: UserLogin):
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4())[:12])
    return get_container().auth_service.login(data.username, data.password, trace_id=trace_id)


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user
