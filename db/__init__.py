"""
数据库模块
PostgreSQL 元数据（videos、chunks、任务状态）
"""
from .metadata import (
    init_metadata_db,
    create_video,
    update_video_status,
    get_video_by_id,
    get_videos_by_user,
    create_chunks,
    get_chunks_by_ids,
    get_chunk_ids_by_user,
    delete_video_chunks,
    get_task_status,
)

__all__ = [
    "init_metadata_db",
    "create_video",
    "update_video_status",
    "get_video_by_id",
    "get_videos_by_user",
    "create_chunks",
    "get_chunks_by_ids",
    "get_chunk_ids_by_user",
    "delete_video_chunks",
    "get_task_status",
]
