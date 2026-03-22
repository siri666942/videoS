from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from backend.core.settings import Settings, get_settings


security_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


class TokenManager:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _encode(self, payload: dict[str, Any], expires_in: timedelta) -> str:
        return jwt.encode(
            {**payload, "exp": datetime.utcnow() + expires_in},
            self.settings.auth_jwt_secret,
            algorithm=self.settings.auth_jwt_algorithm,
        )

    def create_access_token(self, user_id: str, username: str) -> str:
        return self._encode(
            {"sub": user_id, "username": username},
            timedelta(hours=self.settings.auth_jwt_expire_hours),
        )

    def create_video_token(self, user_id: str, video_filename: str) -> str:
        return self._encode({"sub": user_id, "video": video_filename}, timedelta(hours=1))

    def create_download_token(self, user_id: str, filename: str) -> str:
        return self._encode({"sub": user_id, "file": filename}, timedelta(minutes=10))

    def decode_token(self, token: str) -> dict[str, Any] | None:
        try:
            return jwt.decode(
                token,
                self.settings.auth_jwt_secret,
                algorithms=[self.settings.auth_jwt_algorithm],
            )
        except JWTError:
            return None


def decode_token(token: str) -> dict[str, Any] | None:
    return TokenManager(get_settings()).decode_token(token)


def create_access_token(user_id: str, username: str) -> str:
    return TokenManager(get_settings()).create_access_token(user_id, username)


def create_video_token(user_id: str, video_filename: str) -> str:
    return TokenManager(get_settings()).create_video_token(user_id, video_filename)


def create_download_token(user_id: str, filename: str) -> str:
    return TokenManager(get_settings()).create_download_token(user_id, filename)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="需要登录",
            headers={"WWW-Authenticate": "Bearer"},
        )
    from backend.core.container import get_container

    user = get_container().auth_service.get_current_user(credentials.credentials)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已过期或无效",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"id": user.id, "username": user.username}
