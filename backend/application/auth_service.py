from __future__ import annotations

import sqlite3

from fastapi import HTTPException

from backend.core.security import TokenManager, hash_password, verify_password
from backend.core.settings import Settings
from backend.domain.models import User
from backend.infrastructure.monitoring.operation_logs import OperationLogService


class AuthService:
    def __init__(self, settings: Settings, user_repository, token_manager: TokenManager, operation_logs: OperationLogService):
        self.settings = settings
        self.user_repository = user_repository
        self.token_manager = token_manager
        self.operation_logs = operation_logs

    def _serialize_user(self, user: User) -> dict:
        return {"id": user.id, "username": user.username}

    def _log(self, trace_id: str | None, op_type: str, status: str, message: str | None = None, error_detail: str | None = None, user: User | None = None):
        if not trace_id:
            return
        self.operation_logs.log_stage(
            trace_id=trace_id,
            op_type=op_type,
            stage="auth",
            stage_order=1,
            status=status,
            duration_ms=0,
            message=message,
            error_detail=error_detail,
            user_id=user.id if user else None,
            username=user.username if user else None,
        )

    def create_user(self, username: str, password: str) -> User:
        user = self.user_repository.create_user(username, hash_password(password))
        self.settings.ensure_user_dirs(user.id)
        return user

    def register(self, username: str, password: str, trace_id: str | None = None) -> dict:
        if not username or len(username) < 2:
            self._log(trace_id, "register", "failed", error_detail="用户名至少2个字符")
            raise HTTPException(status_code=400, detail="用户名至少2个字符")
        if not password or len(password) < 6:
            self._log(trace_id, "register", "failed", error_detail="密码至少6个字符")
            raise HTTPException(status_code=400, detail="密码至少6个字符")
        try:
            user = self.create_user(username, password)
        except sqlite3.IntegrityError:
            self._log(trace_id, "register", "failed", error_detail="用户名已存在")
            raise HTTPException(status_code=400, detail="用户名已存在") from None
        token = self.token_manager.create_access_token(user.id, user.username)
        self._log(trace_id, "register", "success", message="注册成功", user=user)
        return {"access_token": token, "user": self._serialize_user(user)}

    def login(self, username: str, password: str, trace_id: str | None = None) -> dict:
        if self.settings.auth_enable_test_login_bypass and username == "y" and not (password or "").strip():
            user = self.get_user_by_username("y") or self.create_user("y", "test")
            token = self.token_manager.create_access_token(user.id, user.username)
            self._log(trace_id, "login", "success", message="登录成功", user=user)
            return {"access_token": token, "user": self._serialize_user(user)}

        auth_record = self.user_repository.get_auth_record(username)
        if not auth_record or not verify_password(password, auth_record.password_hash):
            self._log(trace_id, "login", "failed", error_detail="用户名或密码错误")
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        token = self.token_manager.create_access_token(auth_record.user.id, auth_record.user.username)
        self._log(trace_id, "login", "success", message="登录成功", user=auth_record.user)
        return {"access_token": token, "user": self._serialize_user(auth_record.user)}

    def get_user_by_id(self, user_id: str) -> User | None:
        return self.user_repository.get_by_id(user_id)

    def get_user_by_username(self, username: str) -> User | None:
        return self.user_repository.get_by_username(username)

    def get_current_user(self, token: str) -> User | None:
        payload = self.token_manager.decode_token(token)
        if not payload:
            return None
        return self.get_user_by_id(payload.get("sub", ""))

    def create_video_token(self, user_id: str, video_filename: str) -> str:
        return self.token_manager.create_video_token(user_id, video_filename)

    def create_download_token(self, user_id: str, filename: str) -> str:
        return self.token_manager.create_download_token(user_id, filename)

    def decode_token(self, token: str) -> dict | None:
        return self.token_manager.decode_token(token)
