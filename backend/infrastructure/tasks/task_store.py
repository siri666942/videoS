from __future__ import annotations

from backend.domain.models import TaskStatus
from backend.infrastructure.repositories.metadata_repository import MetadataRepository


class HybridTaskStore:
    def __init__(self, metadata_repository: MetadataRepository):
        self.metadata_repository = metadata_repository
        self._tasks: dict[str, dict] = {}

    def _task_key(self, user_id: str, task_id: str) -> str:
        return f"{user_id}:{task_id}"

    def create_pending(self, user_id: str, task_id: str, video_name: str, video_path: str) -> None:
        if self.metadata_repository.enabled:
            self.metadata_repository.create_video(
                user_id=user_id,
                filename=video_name,
                storage_path=video_path,
                task_id=task_id,
            )
            return
        self._tasks[self._task_key(user_id, task_id)] = {
            "status": "pending",
            "progress": 0,
            "message": "等待处理...",
            "video_name": video_name,
            "video_path": video_path,
        }

    def update(
        self,
        user_id: str,
        task_id: str,
        status: str,
        progress: int | None = None,
        message: str | None = None,
    ) -> None:
        if self.metadata_repository.enabled:
            self.metadata_repository.update_video_status(
                video_id=task_id,
                status=status,
                progress=progress,
                message=message,
            )
            return
        task = self._tasks.get(self._task_key(user_id, task_id))
        if not task:
            return
        task["status"] = status
        if progress is not None:
            task["progress"] = progress
        if message is not None:
            task["message"] = message

    def get(self, user_id: str, task_id: str) -> TaskStatus | None:
        if self.metadata_repository.enabled:
            task = self.metadata_repository.get_task_status(user_id=user_id, task_id=task_id)
            if not task:
                return None
            return TaskStatus(**task)
        task = self._tasks.get(self._task_key(user_id, task_id))
        if not task:
            return None
        return TaskStatus(
            task_id=task_id,
            status=task["status"],
            progress=task["progress"],
            message=task["message"],
            video_name=task.get("video_name"),
            video_path=task.get("video_path"),
        )

    def clear_user(self, user_id: str) -> None:
        if self.metadata_repository.enabled:
            return
        prefix = f"{user_id}:"
        for task_key in list(self._tasks.keys()):
            if task_key.startswith(prefix):
                self._tasks.pop(task_key, None)
