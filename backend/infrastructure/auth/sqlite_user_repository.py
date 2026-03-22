from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime

from backend.core.settings import Settings
from backend.domain.models import User, UserAuthRecord


class SQLiteUserRepository:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.settings.users_db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def create_user(self, username: str, password_hash: str) -> User:
        user = User(id=str(uuid.uuid4()), username=username)
        created_at = datetime.utcnow().isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (user.id, user.username, password_hash, created_at),
            )
            conn.commit()
        return user

    def get_auth_record(self, username: str) -> UserAuthRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        if not row:
            return None
        return UserAuthRecord(
            user=User(id=row["id"], username=row["username"]),
            password_hash=row["password_hash"],
        )

    def get_by_id(self, user_id: str) -> User | None:
        with self._connect() as conn:
            row = conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return None
        return User(id=row["id"], username=row["username"])

    def get_by_username(self, username: str) -> User | None:
        with self._connect() as conn:
            row = conn.execute("SELECT id, username FROM users WHERE username = ?", (username,)).fetchone()
        if not row:
            return None
        return User(id=row["id"], username=row["username"])
