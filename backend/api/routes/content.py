from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile

from backend.api.schemas import IndexStats, ProcessingStatus, SearchRequest, SearchResponse
from backend.core.container import get_container
from backend.core.security import get_current_user

router = APIRouter(prefix="/api", tags=["content"])


@router.get("/stats", response_model=IndexStats)
async def get_stats(current_user: dict = Depends(get_current_user)):
    stats = get_container().content_service.get_stats(current_user["id"])
    return IndexStats(
        status=stats["status"],
        total_vectors=stats["total_vectors"],
        dimension=stats["dimension"],
        content_type_distribution=stats.get("content_type_distribution", {}),
        video_distribution=stats.get("video_distribution", {}),
    )


@router.get("/videos")
async def get_videos(current_user: dict = Depends(get_current_user)):
    return get_container().content_service.get_videos(current_user["id"])


@router.post("/search", response_model=SearchResponse)
async def search(request: Request, payload: SearchRequest, current_user: dict = Depends(get_current_user)):
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4())[:12])
    return get_container().content_service.search(current_user, payload.query, payload.top_k, trace_id)


@router.post("/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    file: Optional[UploadFile] = File(None),
    files: Optional[List[UploadFile]] = File(None),
    use_audio: bool = Form(True),
    use_visual: bool = Form(True),
):
    return await get_container().content_service.upload_video(
        background_tasks=background_tasks,
        user=current_user,
        file=file,
        files=files,
        use_audio=use_audio,
        use_visual=use_visual,
    )


@router.get("/task/{task_id}", response_model=ProcessingStatus)
async def get_task_status(task_id: str, current_user: dict = Depends(get_current_user)):
    return get_container().content_service.get_task_status(current_user["id"], task_id)


@router.delete("/index")
async def clear_index(current_user: dict = Depends(get_current_user)):
    return get_container().content_service.clear_index(current_user["id"])


@router.get("/video/{video_name}")
async def get_video_info(video_name: str, current_user: dict = Depends(get_current_user)):
    return get_container().content_service.get_video_info(current_user["id"], video_name)


@router.get("/video-stream")
async def video_stream(t: str, v: str):
    return get_container().content_service.stream_video(t, v)


@router.post("/export-clip")
async def export_video_clip(
    request: Request,
    current_user: dict = Depends(get_current_user),
    video_name: str = Form(...),
    start_time: float = Form(...),
    end_time: float = Form(...),
):
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4())[:12])
    return get_container().content_service.export_video_clip(current_user, trace_id, video_name, start_time, end_time)


@router.get("/download")
async def download_clip(t: str | None = None, f: str | None = None):
    return get_container().content_service.download_clip(t, f)
