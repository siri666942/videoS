from __future__ import annotations

from backend.api.schemas import TokenResponse, UserCreate, UserLogin, UserResponse
from backend.core.security import (
    create_access_token,
    create_download_token,
    create_video_token,
    decode_token,
    get_current_user,
    hash_password,
    security_scheme,
    verify_password,
)


def _auth_service():
    from backend.core.container import get_container

    return get_container().auth_service


def init_db():
    from backend.core.container import get_container

    get_container().user_repository.init_schema()


def create_user(username: str, password: str) -> dict:
    user = _auth_service().create_user(username, password)
    return {"id": user.id, "username": user.username}


def verify_user(username: str, password: str):
    try:
        return _auth_service().login(username, password)["user"]
    except Exception:
        return None


def get_user_by_id(user_id: str):
    user = _auth_service().get_user_by_id(user_id)
    return {"id": user.id, "username": user.username} if user else None


def get_user_by_username(username: str):
    user = _auth_service().get_user_by_username(username)
    return {"id": user.id, "username": user.username} if user else None
