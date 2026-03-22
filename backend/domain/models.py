from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class User:
    id: str
    username: str


@dataclass(slots=True)
class UserAuthRecord:
    user: User
    password_hash: str


@dataclass(slots=True)
class TaskStatus:
    task_id: str
    status: str
    progress: float
    message: str
    video_name: Optional[str] = None
    video_path: Optional[str] = None
