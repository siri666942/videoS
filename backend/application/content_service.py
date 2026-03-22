from __future__ import annotations

import os
import time
import traceback
import uuid
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.core.settings import Settings
from backend.infrastructure.monitoring.operation_logs import OperationLogService
from backend.infrastructure.repositories.metadata_repository import MetadataRepository
from backend.infrastructure.tasks.task_store import HybridTaskStore

CHUNK_SIZE = 1024 * 1024


class ContentService:
    def __init__(
        self,
        settings: Settings,
        auth_service,
        metadata_repository: MetadataRepository,
        task_store: HybridTaskStore,
        provider_registry,
        vector_store_factory,
        operation_logs: OperationLogService,
    ):
        self.settings = settings
        self.auth_service = auth_service
        self.metadata_repository = metadata_repository
        self.task_store = task_store
        self.provider_registry = provider_registry
        self.vector_store_factory = vector_store_factory
        self.operation_logs = operation_logs

    def _log(
        self,
        trace_id: str,
        op_type: str,
        stage: str,
        stage_order: int,
        status: str,
        duration_ms: int | None = None,
        message: str | None = None,
        error_detail: str | None = None,
        user_id: str | None = None,
        username: str | None = None,
        extra: dict | None = None,
    ) -> None:
        self.operation_logs.log_stage(
            trace_id=trace_id,
            op_type=op_type,
            stage=stage,
            stage_order=stage_order,
            status=status,
            duration_ms=duration_ms,
            message=message,
            error_detail=error_detail,
            user_id=user_id,
            username=username,
            extra=extra,
        )

    def _get_store(self, user_id: str):
        return self.vector_store_factory.get_store(user_id)

    def get_stats(self, user_id: str) -> dict:
        return self._get_store(user_id).get_stats()

    def get_videos(self, user_id: str) -> list[str]:
        return self._get_store(user_id).get_all_videos()

    def search(self, user: dict, query: str, top_k: int, trace_id: str) -> dict:
        if not query.strip():
            self._log(trace_id, "search", "validate", 0, "failed", 0, None, "请输入搜索内容", user["id"], user["username"])
            return {"success": False, "message": "请输入搜索内容", "results": []}

        store = self._get_store(user["id"])
        if store.get_stats().get("total_vectors", 0) == 0:
            self._log(trace_id, "search", "validate", 0, "failed", 0, None, "索引为空", user["id"], user["username"])
            return {"success": False, "message": "索引为空，请先上传并处理视频", "results": []}

        try:
            t0 = time.perf_counter()
            query_embedding = self.provider_registry.get_embedding_model().embed_text(query)
            self._log(trace_id, "search", "embedding", 1, "success", int((time.perf_counter() - t0) * 1000), "查询向量生成完成", user["id"], user["username"])

            t0 = time.perf_counter()
            results = store.search(query_embedding, top_k=top_k or self.settings.search_top_k)
            self._log(trace_id, "search", "faiss_search", 2, "success", int((time.perf_counter() - t0) * 1000), f"找到 {len(results)} 个结果", user["id"], user["username"])
            if not results:
                return {"success": True, "message": "未找到匹配的内容", "results": []}
            return {
                "success": True,
                "message": f"找到 {len(results)} 个匹配结果",
                "results": [
                    {
                        "rank": result.rank,
                        "score": round(result.score, 4),
                        "video_name": result.chunk.video_name,
                        "video_path": result.chunk.video_path,
                        "start_time": result.chunk.start_time,
                        "end_time": result.chunk.end_time,
                        "display_time": result.chunk.get_display_time(),
                        "content_type": result.chunk.content_type,
                        "text": result.chunk.text,
                    }
                    for result in results
                ],
            }
        except Exception as exc:
            self._log(trace_id, "search", "error", 99, "failed", 0, None, str(exc), user["id"], user["username"])
            return {"success": False, "message": f"搜索失败: {exc}", "results": []}

    async def upload_video(
        self,
        background_tasks: BackgroundTasks,
        user: dict,
        file: UploadFile | None = None,
        files: list[UploadFile] | None = None,
        use_audio: bool = True,
        use_visual: bool = True,
    ) -> dict:
        upload_files = list(files) if files else ([file] if file else [])
        if not upload_files or not any(item and item.filename for item in upload_files):
            raise HTTPException(status_code=400, detail="请选择视频文件")
        if not use_audio and not use_visual:
            raise HTTPException(status_code=400, detail="请至少选择一种内容类型")

        self.settings.ensure_user_dirs(user["id"])
        user_dirs = self.settings.get_user_dirs(user["id"])
        task_ids: list[str] = []

        for upload in upload_files:
            if not upload or not upload.filename:
                continue
            task_id = str(uuid.uuid4())
            video_path = user_dirs["videos"] / f"{task_id}_{upload.filename}"
            with open(video_path, "wb") as buffer:
                while chunk := await upload.read(CHUNK_SIZE):
                    buffer.write(chunk)
            self.task_store.create_pending(user["id"], task_id, upload.filename, str(video_path))
            self._log(
                task_id,
                "upload",
                "receive",
                0,
                "success",
                0,
                "文件已接收",
                user["id"],
                user["username"],
                extra={"video_name": upload.filename, "file_count": len(upload_files)},
            )
            background_tasks.add_task(self.process_video_task, user["id"], task_id, str(video_path), upload.filename, use_audio, use_visual)
            task_ids.append(task_id)

        response = {"task_ids": task_ids, "message": "视频已上传，开始处理"}
        if len(task_ids) == 1:
            response["task_id"] = task_ids[0]
        return response

    def get_task_status(self, user_id: str, task_id: str) -> dict:
        task = self.task_store.get(user_id, task_id)
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")
        return {"task_id": task.task_id, "status": task.status, "progress": task.progress, "message": task.message}

    def clear_index(self, user_id: str) -> dict:
        if self.metadata_repository.enabled:
            self.metadata_repository.delete_video_chunks(user_id=user_id)
        self._get_store(user_id).clear()
        self.task_store.clear_user(user_id)
        return {"success": True, "message": "索引已清空"}

    def _find_user_file(self, user_id: str, directory_name: str, needle: str) -> Path | None:
        target_dir = self.settings.get_user_dirs(user_id)[directory_name]
        if not target_dir.exists():
            return None
        for filename in os.listdir(target_dir):
            if needle in filename or filename == needle:
                candidate = target_dir / filename
                if candidate.exists():
                    return candidate
        return None

    def get_video_info(self, user_id: str, video_name: str) -> dict:
        video_path = self._find_user_file(user_id, "videos", video_name)
        if not video_path:
            raise HTTPException(status_code=404, detail="视频文件不存在")
        token = self.auth_service.create_video_token(user_id, video_path.name)
        return {"success": True, "video_url": f"/api/video-stream?t={token}&v={video_path.name}", "filename": video_path.name}

    def stream_video(self, token: str, video_filename: str):
        payload = self.auth_service.decode_token(token)
        if not payload or payload.get("video") != video_filename:
            raise HTTPException(status_code=403, detail="无效的访问令牌")
        video_path = self.settings.get_user_dirs(payload.get("sub"))["videos"] / video_filename
        if not video_path.exists():
            raise HTTPException(status_code=404, detail="视频不存在")
        return FileResponse(video_path, media_type="video/mp4")

    def export_video_clip(self, user: dict, trace_id: str, video_name: str, start_time: float, end_time: float) -> dict:
        from moviepy import VideoFileClip

        video_path = self._find_user_file(user["id"], "videos", video_name)
        if not video_path:
            self._log(trace_id, "export_clip", "export", 1, "failed", 0, None, "视频文件不存在", user["id"], user["username"])
            raise HTTPException(status_code=404, detail="视频文件不存在")
        if end_time <= start_time:
            raise HTTPException(status_code=400, detail="结束时间必须大于开始时间")

        exports_dir = self.settings.get_user_dirs(user["id"])["exports"]
        t0 = time.perf_counter()
        try:
            clip_id = str(uuid.uuid4())[:8]
            export_filename = f"clip_{clip_id}_{start_time:.0f}s-{end_time:.0f}s.mp4"
            export_path = exports_dir / export_filename
            video = VideoFileClip(str(video_path))
            clip = video.subclipped(max(0, start_time), min(end_time, video.duration))
            clip.write_videofile(str(export_path), codec="libx264", audio_codec="aac")
            clip.close()
            video.close()
            download_token = self.auth_service.create_download_token(user["id"], export_filename)
            self._log(trace_id, "export_clip", "export", 1, "success", int((time.perf_counter() - t0) * 1000), "导出完成", user["id"], user["username"])
            return {"success": True, "download_url": f"/api/download?t={download_token}&f={export_filename}", "filename": export_filename}
        except Exception as exc:
            self._log(trace_id, "export_clip", "export", 1, "failed", 0, None, str(exc), user["id"], user["username"])
            raise HTTPException(status_code=500, detail=f"导出失败: {exc}") from exc

    def download_clip(self, token: str | None, filename: str | None):
        if not token or not filename:
            raise HTTPException(status_code=400, detail="缺少参数")
        payload = self.auth_service.decode_token(token)
        if not payload or payload.get("file") != filename:
            raise HTTPException(status_code=403, detail="无效的下载链接")
        file_path = self.settings.get_user_dirs(payload.get("sub"))["exports"] / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="文件不存在")
        return FileResponse(file_path, media_type="video/mp4", filename=filename, headers={"Content-Disposition": f"attachment; filename={filename}"})

    def process_video_task(self, user_id: str, task_id: str, video_path: str, video_name: str, use_audio: bool, use_visual: bool) -> None:
        user = self.auth_service.get_user_by_id(user_id)
        username = user.username if user else None
        try:
            self.task_store.update(user_id, task_id, "processing", 5, "正在处理视频...")

            t0 = time.perf_counter()
            video_processor = self.provider_registry.get_video_processor(temp_dir=str(self.settings.get_user_dirs(user_id)["temp"]))
            processed_video = video_processor.process_video(video_path)
            self._log(task_id, "upload", "video_process", 1, "success", int((time.perf_counter() - t0) * 1000), f"时长 {processed_video.duration:.1f}秒", user_id, username, extra={"video_name": video_name})
            self.task_store.update(user_id, task_id, "processing", 20, f"视频处理完成，时长 {processed_video.duration:.1f}秒")

            chunker = self.provider_registry.get_chunker()
            all_chunks = []

            if use_audio and processed_video.audio_path:
                self.task_store.update(user_id, task_id, "processing", 25, "正在进行语音识别...")
                t0 = time.perf_counter()
                try:
                    transcription = self.provider_registry.get_asr_model().transcribe_file(processed_video.audio_path)
                    audio_chunks = chunker.create_audio_chunks(processed_video, transcription)
                    all_chunks.extend(audio_chunks)
                    self._log(task_id, "upload", "asr", 2, "success", int((time.perf_counter() - t0) * 1000), f"生成 {len(audio_chunks)} 个语音片段", user_id, username)
                    self.task_store.update(user_id, task_id, "processing", 40, f"语音识别完成，生成 {len(audio_chunks)} 个片段")
                except Exception as exc:
                    self._log(task_id, "upload", "asr", 2, "failed", int((time.perf_counter() - t0) * 1000), None, str(exc), user_id, username)
                    self.task_store.update(user_id, task_id, "processing", 40, f"语音识别失败: {exc}")

            if use_visual and processed_video.frames:
                self.task_store.update(user_id, task_id, "processing", 45, "正在创建画面片段...")
                t0 = time.perf_counter()
                frame_descriptions = [{"frame": frame, "description": f"画面片段 {index + 1}"} for index, frame in enumerate(processed_video.frames)]
                visual_chunks = chunker.create_visual_chunks(processed_video, frame_descriptions)
                all_chunks.extend(visual_chunks)
                self._log(task_id, "upload", "visual_chunk", 3, "success", int((time.perf_counter() - t0) * 1000), f"生成 {len(visual_chunks)} 个画面片段", user_id, username)
                self.task_store.update(user_id, task_id, "processing", 85, f"画面片段创建完成，生成 {len(visual_chunks)} 个片段")

            if not all_chunks:
                self._log(task_id, "upload", "no_content", 4, "failed", 0, None, "未能从视频中提取任何内容", user_id, username)
                self.task_store.update(user_id, task_id, "failed", 100, "未能从视频中提取任何内容")
                return

            self.task_store.update(user_id, task_id, "processing", 88, "正在生成向量...")
            t0 = time.perf_counter()
            embedding_model = self.provider_registry.get_embedding_model()
            audio_texts = [chunk.text for chunk in all_chunks if chunk.content_type == "audio"]
            visual_paths = [chunk.metadata["frame_path"] for chunk in all_chunks if chunk.content_type == "visual"]
            audio_embeddings = embedding_model.embed_texts(audio_texts) if audio_texts else []
            visual_embeddings = embedding_model.embed_images(visual_paths) if visual_paths else []

            audio_index = 0
            visual_index = 0
            embeddings = []
            for chunk in all_chunks:
                if chunk.content_type == "audio":
                    embeddings.append(audio_embeddings[audio_index])
                    audio_index += 1
                else:
                    embeddings.append(visual_embeddings[visual_index])
                    visual_index += 1
            self._log(task_id, "upload", "embedding", 5, "success", int((time.perf_counter() - t0) * 1000), f"生成 {len(embeddings)} 个向量", user_id, username)

            self.task_store.update(user_id, task_id, "processing", 95, "正在保存索引...")
            t0 = time.perf_counter()
            store = self._get_store(user_id)
            if self.settings.use_qdrant:
                store.create_index()
            elif getattr(store, "index", None) is None:
                store.create_index()
            chunk_ids = None
            if self.metadata_repository.enabled:
                chunk_ids = self.metadata_repository.create_chunks(task_id, [chunk.to_dict() for chunk in all_chunks])
                self.metadata_repository.update_video_status(task_id, "processing", duration=processed_video.duration)
            store.add_chunks(all_chunks, embeddings, chunk_ids=chunk_ids)
            store.save()
            self._log(task_id, "upload", "save_index", 6, "success", int((time.perf_counter() - t0) * 1000), f"保存 {len(all_chunks)} 个片段", user_id, username)

            video_processor.cleanup_temp_files(processed_video)
            self.task_store.update(user_id, task_id, "completed", 100, f"处理完成！生成 {len(all_chunks)} 个片段")
        except Exception as exc:
            self._log(task_id, "upload", "exception", 99, "failed", 0, None, traceback.format_exc(), user_id, username)
            self.task_store.update(user_id, task_id, "failed", 100, f"处理失败: {exc}")
