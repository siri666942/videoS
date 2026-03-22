from __future__ import annotations

from typing import Any

from backend.core.settings import Settings


class MetadataRepository:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def enabled(self) -> bool:
        return self.settings.use_postgres

    def init_schema(self) -> bool:
        if not self.enabled:
            return False
        from backend.db.metadata import init_metadata_db

        return init_metadata_db()

    def create_video(self, user_id: str, filename: str, storage_path: str, task_id: str) -> str | None:
        if not self.enabled:
            return None
        from backend.db.metadata import create_video

        return create_video(user_id=user_id, filename=filename, storage_path=storage_path, task_id=task_id)

    def update_video_status(
        self,
        video_id: str,
        status: str,
        progress: int | None = None,
        message: str | None = None,
        duration: float | None = None,
    ) -> bool:
        if not self.enabled:
            return False
        from backend.db.metadata import update_video_status

        return update_video_status(
            video_id=video_id,
            status=status,
            progress=progress,
            message=message,
            duration=duration,
        )

    def create_chunks(self, video_id: str, chunks_data: list[dict[str, Any]]) -> list[str]:
        if not self.enabled:
            return []
        from backend.db.metadata import create_chunks

        return create_chunks(video_id=video_id, chunks_data=chunks_data)

    def get_task_status(self, user_id: str, task_id: str) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        from backend.db.metadata import get_task_status

        return get_task_status(user_id=user_id, task_id=task_id)

    def delete_video_chunks(self, user_id: str, video_id: str | None = None) -> int:
        if not self.enabled:
            return 0
        from backend.db.metadata import delete_video_chunks

        return delete_video_chunks(user_id=user_id, video_id=video_id)
