"""
videoS - FastAPI后端
提供视频索引构建和检索功能的REST API
前后端分离，支持用户登录与按用户隔离数据
"""
import os
import sys
import shutil
import time
import uuid
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks, Depends, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from monitoring import init_monitor_db, log_stage
from monitoring.db import get_conn as get_monitor_conn
from monitoring.middleware import MonitorMiddleware
from auth import (
    init_db,
    get_current_user,
    get_user_by_id,
    create_user,
    verify_user,
    get_user_by_username,
    create_access_token,
    create_video_token,
    create_download_token,
    decode_token,
    TokenResponse,
    UserCreate,
    UserLogin,
)

# 确保首次导入时数据库已初始化（兼容 TestClient、脚本等场景）
Config.ensure_dirs()
init_db()
from models.embedding import EmbeddingModel
from models.vlm import VLMModel
from models.asr import ASRModel
from processing.video_processor import VideoProcessor
from processing.chunker import ContentChunker, ContentChunk
from storage import get_vector_store
from config import use_postgres, use_qdrant


# ==================== 数据模型 ====================

class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str
    top_k: int = 10


class SearchResultItem(BaseModel):
    """搜索结果项"""
    rank: int
    score: float
    video_name: str
    video_path: str
    start_time: float
    end_time: float
    display_time: str
    content_type: str
    text: str


class SearchResponse(BaseModel):
    """搜索响应模型"""
    success: bool
    message: str
    results: List[SearchResultItem] = []


class IndexStats(BaseModel):
    """索引统计信息"""
    status: str
    total_vectors: int
    dimension: int
    content_type_distribution: dict = {}
    video_distribution: dict = {}


class ProcessingStatus(BaseModel):
    """处理状态"""
    task_id: str
    status: str  # pending, processing, completed, failed
    progress: float  # 0-100
    message: str


# ==================== 全局变量 ====================

# 延迟加载的模型实例
_embedding_model: Optional[EmbeddingModel] = None
_vlm_model: Optional[VLMModel] = None
_asr_model: Optional[ASRModel] = None
_video_processor: Optional[VideoProcessor] = None
_chunker: Optional[ContentChunker] = None
# 处理任务状态（未使用 PG 时内存 fallback）
processing_tasks: dict = {}


def get_embedding_model() -> EmbeddingModel:
    """获取Embedding模型（延迟加载）"""
    global _embedding_model
    if _embedding_model is None:
        print("正在加载Embedding模型...")
        _embedding_model = EmbeddingModel()
    return _embedding_model


def get_vlm_model() -> VLMModel:
    """获取VLM模型（延迟加载）"""
    global _vlm_model
    if _vlm_model is None:
        print("正在加载VLM模型...")
        _vlm_model = VLMModel()
    return _vlm_model


def get_asr_model() -> ASRModel:
    """获取ASR模型（延迟加载）"""
    global _asr_model
    if _asr_model is None:
        print("正在加载ASR模型...")
        _asr_model = ASRModel()
    return _asr_model


def get_video_processor() -> VideoProcessor:
    """获取视频处理器"""
    global _video_processor
    if _video_processor is None:
        _video_processor = VideoProcessor()
    return _video_processor


def get_chunker() -> ContentChunker:
    """获取内容分段器"""
    global _chunker
    if _chunker is None:
        _chunker = ContentChunker()
    return _chunker


def get_store(user_id: str):
    """获取用户专属的向量存储（FAISS 或 Qdrant）"""
    return get_vector_store(user_id)


# ==================== 应用生命周期 ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    Config.ensure_dirs()
    init_db()
    init_monitor_db()
    if use_postgres():
        from db.metadata import init_metadata_db
        init_metadata_db()
    print("videoS 已启动 (前后端分离)")
    print(f"  - PostgreSQL 元数据: {'启用' if use_postgres() else '未配置'}")
    print(f"  - Qdrant 向量: {'启用' if use_qdrant() else 'FAISS'}")
    print(f"API文档: http://127.0.0.1:8000/docs")
    yield
    print("服务已关闭")


# ==================== 创建FastAPI应用 ====================

app = FastAPI(
    title="videoS",
    description="基于向量数据库的智能视频内容检索系统",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(MonitorMiddleware)

# 前端静态文件（React 构建产物；exe 模式下在 _MEIPASS）
if getattr(sys, "frozen", False):
    frontend_dist = os.path.join(sys._MEIPASS, "frontend", "dist")
else:
    frontend_dist = os.path.join(os.path.dirname(__file__), "frontend", "dist")
if os.path.exists(frontend_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")


# ==================== 认证路由（公开） ====================

@app.post("/api/auth/register", response_model=TokenResponse)
async def register(request: Request, data: UserCreate):
    """用户注册"""
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4())[:12])
    if not data.username or len(data.username) < 2:
        log_stage(trace_id, "register", "auth", 1, "failed", 0, None, "用户名至少2个字符")
        raise HTTPException(status_code=400, detail="用户名至少2个字符")
    if not data.password or len(data.password) < 6:
        log_stage(trace_id, "register", "auth", 1, "failed", 0, None, "密码至少6个字符")
        raise HTTPException(status_code=400, detail="密码至少6个字符")
    try:
        user = create_user(data.username, data.password)
        Config.ensure_user_dirs(user["id"])
        token = create_access_token(user["id"], user["username"])
        log_stage(trace_id, "register", "auth", 1, "success", 0, "注册成功",
                  user_id=user["id"], username=user["username"])
        return TokenResponse(
            access_token=token,
            user={"id": user["id"], "username": user["username"]},
        )
    except HTTPException as he:
        if he.status_code == 400:
            log_stage(trace_id, "register", "auth", 1, "failed", 0, None, he.detail)
        raise
    except Exception as e:
        log_stage(trace_id, "register", "auth", 1, "failed", 0, None, str(e))
        raise


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(request: Request, data: UserLogin):
    """用户登录"""
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4())[:12])
    try:
        # 测试快捷方式：用户名 y，密码留空，直接放行（用于快速测试 UI）
        if data.username == "y" and (not data.password or not str(data.password).strip()):
            user = get_user_by_username("y")
            if not user:
                user = create_user("y", "test")
            token = create_access_token(user["id"], user["username"])
            log_stage(trace_id, "login", "auth", 1, "success", 0, "登录成功",
                      user_id=user["id"], username=user["username"])
            return TokenResponse(
                access_token=token,
                user={"id": user["id"], "username": user["username"]},
            )
        user = verify_user(data.username, data.password)
        if not user:
            log_stage(trace_id, "login", "auth", 1, "failed", 0, None, "用户名或密码错误")
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        token = create_access_token(user["id"], user["username"])
        log_stage(trace_id, "login", "auth", 1, "success", 0, "登录成功",
                  user_id=user["id"], username=user["username"])
        return TokenResponse(
            access_token=token,
            user={"id": user["id"], "username": user["username"]},
        )
    except HTTPException:
        raise


@app.get("/api/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """获取当前用户信息"""
    return current_user


# ==================== 受保护API路由 ====================

@app.get("/api/stats")
async def get_stats(
    current_user: dict = Depends(get_current_user)
) -> IndexStats:
    """获取索引统计信息"""
    store = get_store(current_user["id"])
    stats = store.get_stats()
    return IndexStats(
        status=stats["status"],
        total_vectors=stats["total_vectors"],
        dimension=stats["dimension"],
        content_type_distribution=stats.get("content_type_distribution", {}),
        video_distribution=stats.get("video_distribution", {})
    )


@app.get("/api/videos")
async def get_videos(
    current_user: dict = Depends(get_current_user)
) -> List[str]:
    """获取已索引的视频列表"""
    store = get_store(current_user["id"])
    return store.get_all_videos()


@app.post("/api/search")
async def search(
    req: Request,
    request: SearchRequest,
    current_user: dict = Depends(get_current_user)
) -> SearchResponse:
    """搜索视频内容"""
    trace_id = getattr(req.state, "trace_id", str(uuid.uuid4())[:12])
    if not request.query.strip():
        log_stage(trace_id, "search", "validate", 0, "failed", 0, None, "请输入搜索内容",
                  user_id=current_user["id"], username=current_user["username"])
        return SearchResponse(
            success=False,
            message="请输入搜索内容",
            results=[]
        )
    
    store = get_store(current_user["id"])
    if store.get_stats().get("total_vectors", 0) == 0:
        log_stage(trace_id, "search", "validate", 0, "failed", 0, None, "索引为空",
                  user_id=current_user["id"], username=current_user["username"])
        return SearchResponse(
            success=False,
            message="索引为空，请先上传并处理视频",
            results=[]
        )
    
    try:
        # 1. 生成查询向量
        t0 = time.perf_counter()
        embedding_model = get_embedding_model()
        query_embedding = embedding_model.embed_text(request.query)
        dur = int((time.perf_counter() - t0) * 1000)
        log_stage(trace_id, "search", "embedding", 1, "success", dur, "查询向量生成完成",
                  user_id=current_user["id"], username=current_user["username"])
        
        # 2. 搜索
        t0 = time.perf_counter()
        results = store.search(query_embedding, top_k=request.top_k)
        dur = int((time.perf_counter() - t0) * 1000)
        log_stage(trace_id, "search", "faiss_search", 2, "success", dur,
                  f"找到 {len(results)} 个结果", user_id=current_user["id"], username=current_user["username"])
        
        if not results:
            return SearchResponse(
                success=True,
                message="未找到匹配的内容",
                results=[]
            )
        
        result_items = []
        for r in results:
            chunk = r.chunk
            result_items.append(SearchResultItem(
                rank=r.rank,
                score=round(r.score, 4),
                video_name=chunk.video_name,
                video_path=chunk.video_path,
                start_time=chunk.start_time,
                end_time=chunk.end_time,
                display_time=chunk.get_display_time(),
                content_type=chunk.content_type,
                text=chunk.text
            ))
        
        return SearchResponse(
            success=True,
            message=f"找到 {len(result_items)} 个匹配结果",
            results=result_items
        )
        
    except Exception as e:
        log_stage(trace_id, "search", "error", 99, "failed", 0, None, str(e),
                  user_id=current_user["id"], username=current_user["username"])
        return SearchResponse(
            success=False,
            message=f"搜索失败: {str(e)}",
            results=[]
        )


CHUNK_SIZE = 1024 * 1024  # 1MB 流式写入块大小


@app.post("/api/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    file: Optional[UploadFile] = File(None),
    files: Optional[List[UploadFile]] = File(None),
    use_audio: bool = Form(True),
    use_visual: bool = Form(True)
):
    """
    上传视频并开始处理，支持单文件或多文件
    返回 task_ids 列表，可用于查询处理进度
    """
    upload_files = list(files) if files else ([file] if file else [])
    if not upload_files or not any(f and f.filename for f in upload_files):
        raise HTTPException(status_code=400, detail="请选择视频文件")

    if not use_audio and not use_visual:
        raise HTTPException(status_code=400, detail="请至少选择一种内容类型")

    user_dirs = Config.get_user_dirs(current_user["id"])
    Config.ensure_user_dirs(current_user["id"])

    task_ids = []
    for f in upload_files:
        if not f or not f.filename:
            continue
        task_id = str(uuid.uuid4())
        video_filename = f"{task_id}_{f.filename}"
        video_path = os.path.join(user_dirs["videos"], video_filename)

        with open(video_path, "wb") as buffer:
            while chunk := await f.read(CHUNK_SIZE):
                buffer.write(chunk)

        video_id = task_id
        if use_postgres():
            from db.metadata import create_video
            create_video(
                user_id=current_user["id"],
                filename=f.filename,
                storage_path=video_path,
                task_id=task_id,
            )
        else:
            task_key = f"{current_user['id']}:{task_id}"
            processing_tasks[task_key] = {
                "status": "pending",
                "progress": 0,
                "message": "等待处理...",
                "video_name": f.filename,
                "video_path": video_path
            }

        log_stage(task_id, "upload", "receive", 0, "success", 0, "文件已接收",
                  user_id=current_user["id"], username=current_user["username"],
                  extra={"video_name": f.filename, "file_count": len(upload_files)})

        background_tasks.add_task(
            process_video_task,
            current_user["id"],
            task_id,
            video_path,
            f.filename,
            use_audio,
            use_visual
        )
        task_ids.append(task_id)

    return {"task_ids": task_ids, "message": "视频已上传，开始处理"}


@app.get("/api/task/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: dict = Depends(get_current_user)
) -> ProcessingStatus:
    """获取处理任务状态"""
    if use_postgres():
        from db.metadata import get_task_status as db_get_task
        task = db_get_task(current_user["id"], task_id)
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")
        return ProcessingStatus(**task)
    task_key = f"{current_user['id']}:{task_id}"
    if task_key not in processing_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    t = processing_tasks[task_key]
    return ProcessingStatus(
        task_id=task_id,
        status=t["status"],
        progress=t["progress"],
        message=t["message"]
    )


@app.delete("/api/index")
async def clear_index(
    current_user: dict = Depends(get_current_user)
):
    """清空索引"""
    if use_postgres():
        from db.metadata import delete_video_chunks
        delete_video_chunks(current_user["id"])
    store = get_store(current_user["id"])
    store.clear()
    return {"success": True, "message": "索引已清空"}


@app.get("/api/video/{video_name}")
async def get_video_info(
    video_name: str,
    current_user: dict = Depends(get_current_user)
):
    """获取视频信息，返回带 token 的可访问 URL"""
    videos_dir = Config.get_user_dirs(current_user["id"])["videos"]
    for filename in os.listdir(videos_dir):
        if video_name in filename or filename == video_name:
            video_path = os.path.join(videos_dir, filename)
            if os.path.exists(video_path):
                token = create_video_token(current_user["id"], filename)
                return {
                    "success": True,
                    "video_url": f"/api/video-stream?t={token}&v={filename}",
                    "filename": filename
                }
    raise HTTPException(status_code=404, detail="视频文件不存在")


@app.get("/api/video-stream")
async def video_stream(t: str, v: str):
    """通过 token 流式传输视频（供 video 标签 src 使用）"""
    payload = decode_token(t)
    if not payload or payload.get("video") != v:
        raise HTTPException(status_code=403, detail="无效的访问令牌")
    user_id = payload.get("sub")
    videos_dir = Config.get_user_dirs(user_id)["videos"]
    video_path = os.path.join(videos_dir, v)
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="视频不存在")
    return FileResponse(video_path, media_type="video/mp4")


@app.post("/api/export-clip")
async def export_video_clip(
    request: Request,
    current_user: dict = Depends(get_current_user),
    video_name: str = Form(...),
    start_time: float = Form(...),
    end_time: float = Form(...)
):
    """导出视频片段"""
    from moviepy import VideoFileClip
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4())[:12])
    user_dirs = Config.get_user_dirs(current_user["id"])
    videos_dir = user_dirs["videos"]
    exports_dir = user_dirs["exports"]
    
    video_path = None
    video_filename = None
    for filename in os.listdir(videos_dir):
        if video_name in filename or filename == video_name:
            video_path = os.path.join(videos_dir, filename)
            video_filename = filename
            break
    
    if not video_path or not os.path.exists(video_path):
        log_stage(trace_id, "export_clip", "export", 1, "failed", 0, None, "视频文件不存在",
                  user_id=current_user["id"], username=current_user["username"])
        raise HTTPException(status_code=404, detail="视频文件不存在")
    
    try:
        t0 = time.perf_counter()
        clip_id = str(uuid.uuid4())[:8]
        export_filename = f"clip_{clip_id}_{start_time:.0f}s-{end_time:.0f}s.mp4"
        export_path = os.path.join(exports_dir, export_filename)
        
        video = VideoFileClip(video_path)
        start_time = max(0, start_time)
        end_time = min(end_time, video.duration)
        
        clip = video.subclipped(start_time, end_time)
        clip.write_videofile(
            export_path,
            codec='libx264',
            audio_codec='aac'
        )
        
        clip.close()
        video.close()
        
        dur = int((time.perf_counter() - t0) * 1000)
        dl_token = create_download_token(current_user["id"], export_filename)
        log_stage(trace_id, "export_clip", "export", 1, "success", dur, "导出完成",
                  user_id=current_user["id"], username=current_user["username"])
        return {
            "success": True,
            "download_url": f"/api/download?t={dl_token}&f={export_filename}",
            "filename": export_filename
        }
    except Exception as e:
        log_stage(trace_id, "export_clip", "export", 1, "failed", 0, None, str(e),
                  user_id=current_user["id"], username=current_user["username"])
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


@app.get("/api/download")
async def download_clip(t: str = None, f: str = None):
    """通过 token 下载导出的视频片段"""
    if not t or not f:
        raise HTTPException(status_code=400, detail="缺少参数")
    payload = decode_token(t)
    if not payload or payload.get("file") != f:
        raise HTTPException(status_code=403, detail="无效的下载链接")
    user_id = payload.get("sub")
    exports_dir = Config.get_user_dirs(user_id)["exports"]
    file_path = os.path.join(exports_dir, f)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(
        file_path,
        media_type="video/mp4",
        filename=f,
        headers={"Content-Disposition": f"attachment; filename={f}"}
    )


# ==================== 后台任务 ====================

def _update_task_status(user_id: str, task_id: str, status: str, progress: int = None, message: str = None):
    """更新任务状态（PG 或内存）"""
    if use_postgres():
        from db.metadata import update_video_status
        update_video_status(task_id, status, progress=progress, message=message)
    else:
        task_key = f"{user_id}:{task_id}"
        if task_key in processing_tasks:
            processing_tasks[task_key]["status"] = status
            if progress is not None:
                processing_tasks[task_key]["progress"] = progress
            if message is not None:
                processing_tasks[task_key]["message"] = message


def process_video_task(
    user_id: str,
    task_id: str,
    video_path: str,
    video_name: str,
    use_audio: bool,
    use_visual: bool
):
    """后台处理视频任务"""
    trace_id = task_id
    video_id = task_id
    task_key = f"{user_id}:{task_id}"
    user = get_user_by_id(user_id)
    username = user["username"] if user else None
    try:
        _update_task_status(user_id, task_id, "processing", 5, "正在处理视频...")
        
        # 1. 视频处理
        t0 = time.perf_counter()
        user_dirs = Config.get_user_dirs(user_id)
        video_processor = VideoProcessor(temp_dir=user_dirs["temp"])
        processed_video = video_processor.process_video(video_path)
        dur = int((time.perf_counter() - t0) * 1000)
        log_stage(trace_id, "upload", "video_process", 1, "success", dur,
                  f"时长 {processed_video.duration:.1f}秒", user_id=user_id, username=username,
                  extra={"video_name": video_name})
        
        _update_task_status(user_id, task_id, "processing", 20, f"视频处理完成，时长 {processed_video.duration:.1f}秒")
        
        all_chunks = []
        chunker = get_chunker()
        
        # 2. 处理语音内容
        if use_audio and processed_video.audio_path:
            _update_task_status(user_id, task_id, "processing", 25, "正在进行语音识别...")
            t0 = time.perf_counter()
            try:
                asr_model = get_asr_model()
                transcription = asr_model.transcribe_file(processed_video.audio_path)
                audio_chunks = chunker.create_audio_chunks(processed_video, transcription)
                all_chunks.extend(audio_chunks)
                dur = int((time.perf_counter() - t0) * 1000)
                log_stage(trace_id, "upload", "asr", 2, "success", dur,
                          f"生成 {len(audio_chunks)} 个语音片段", user_id=user_id, username=username)
                _update_task_status(user_id, task_id, "processing", 40, f"语音识别完成，生成 {len(audio_chunks)} 个片段")
            except Exception as e:
                dur = int((time.perf_counter() - t0) * 1000)
                log_stage(trace_id, "upload", "asr", 2, "failed", dur, None, str(e),
                         user_id=user_id, username=username)
                print(f"语音识别失败: {e}")
                _update_task_status(user_id, task_id, "processing", 40, f"语音识别失败: {str(e)}")
        
        # 3. 处理画面内容
        if use_visual and processed_video.frames:
            _update_task_status(user_id, task_id, "processing", 45, "正在创建画面片段...")
            t0 = time.perf_counter()
            try:
                frame_descriptions = [
                    {"frame": frame, "description": f"画面片段 {i+1}"}
                    for i, frame in enumerate(processed_video.frames)
                ]
                visual_chunks = chunker.create_visual_chunks(processed_video, frame_descriptions)
                all_chunks.extend(visual_chunks)
                dur = int((time.perf_counter() - t0) * 1000)
                log_stage(trace_id, "upload", "visual_chunk", 3, "success", dur,
                          f"生成 {len(visual_chunks)} 个画面片段", user_id=user_id, username=username)
                _update_task_status(user_id, task_id, "processing", 85, f"画面片段创建完成，生成 {len(visual_chunks)} 个片段")
            except Exception as e:
                dur = int((time.perf_counter() - t0) * 1000)
                log_stage(trace_id, "upload", "visual_chunk", 3, "failed", dur, None, str(e),
                         user_id=user_id, username=username)
                raise
        
        if not all_chunks:
            log_stage(trace_id, "upload", "no_content", 4, "failed", 0,
                      None, "未能从视频中提取任何内容", user_id=user_id, username=username)
            _update_task_status(user_id, task_id, "failed", 100, "未能从视频中提取任何内容")
            return
        
        # 4. 生成向量
        _update_task_status(user_id, task_id, "processing", 88, "正在生成向量...")
        t0 = time.perf_counter()
        try:
            embedding_model = get_embedding_model()
            audio_texts = [c.text for c in all_chunks if c.content_type == "audio"]
            visual_paths = [c.metadata["frame_path"] for c in all_chunks if c.content_type == "visual"]
            audio_embs = embedding_model.embed_texts(audio_texts) if audio_texts else []
            visual_embs = embedding_model.embed_images(visual_paths) if visual_paths else []
            ai, vi = 0, 0
            embeddings = []
            for chunk in all_chunks:
                if chunk.content_type == "audio":
                    embeddings.append(audio_embs[ai])
                    ai += 1
                else:
                    embeddings.append(visual_embs[vi])
                    vi += 1
            dur = int((time.perf_counter() - t0) * 1000)
            log_stage(trace_id, "upload", "embedding", 5, "success", dur,
                      f"生成 {len(embeddings)} 个向量", user_id=user_id, username=username)
        except Exception as e:
            dur = int((time.perf_counter() - t0) * 1000)
            log_stage(trace_id, "upload", "embedding", 5, "failed", dur, None, str(e),
                     user_id=user_id, username=username)
            raise
        
        # 5. 添加到索引
        _update_task_status(user_id, task_id, "processing", 95, "正在保存索引...")
        t0 = time.perf_counter()
        try:
            store = get_store(user_id)
            store.create_index()
            chunk_ids = None
            if use_postgres():
                from db.metadata import create_chunks, update_video_status
                chunks_data = [c.to_dict() for c in all_chunks]
                chunk_ids = create_chunks(video_id, chunks_data)
                update_video_status(video_id, "processing", duration=processed_video.duration)
            store.add_chunks(all_chunks, embeddings, chunk_ids=chunk_ids)
            store.save()
            dur = int((time.perf_counter() - t0) * 1000)
            log_stage(trace_id, "upload", "save_index", 6, "success", dur,
                      f"保存 {len(all_chunks)} 个片段", user_id=user_id, username=username)
        except Exception as e:
            dur = int((time.perf_counter() - t0) * 1000)
            log_stage(trace_id, "upload", "save_index", 6, "failed", dur, None, str(e),
                     user_id=user_id, username=username)
            raise
        
        # 6. 清理临时文件
        video_processor.cleanup_temp_files(processed_video)
        
        _update_task_status(user_id, task_id, "completed", 100, f"处理完成！生成 {len(all_chunks)} 个片段")
        
    except Exception as e:
        import traceback
        err_detail = traceback.format_exc()
        log_stage(trace_id, "upload", "exception", 99, "failed", 0, None, err_detail,
                  user_id=user_id, username=username)
        traceback.print_exc()
        _update_task_status(user_id, task_id, "failed", 100, f"处理失败: {str(e)}")


# ==================== 监控后台 API ====================

@app.get("/api/admin/stats")
async def admin_stats(current_user: dict = Depends(get_current_user)):
    """概览统计：今日/本周 上传数、搜索数、失败数、按 stage 失败分布"""
    from datetime import datetime, timedelta
    conn = get_monitor_conn()
    try:
        now = datetime.utcnow()
        today = now.strftime("%Y-%m-%d")
        week_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        
        def q(sql, args=()):
            r = conn.execute(sql, args).fetchall()
            return r
        
        # 今日统计
        today_upload = q(
            "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'upload' AND stage != 'request'",
            (today + "T00:00:00",)
        )[0][0]
        today_search = q(
            "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'search' AND stage IN ('embedding','faiss_search')",
            (today + "T00:00:00",)
        )[0][0]
        today_failed = q(
            "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND status = 'failed'",
            (today + "T00:00:00",)
        )[0][0]
        
        # 本周统计
        week_upload = q(
            "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'upload' AND stage != 'request'",
            (week_ago + "T00:00:00",)
        )[0][0]
        week_search = q(
            "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'search' AND stage IN ('embedding','faiss_search')",
            (week_ago + "T00:00:00",)
        )[0][0]
        week_failed = q(
            "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND status = 'failed'",
            (week_ago + "T00:00:00",)
        )[0][0]
        
        # 按 stage 失败分布
        stage_failures = q(
            "SELECT op_type, stage, COUNT(*) as cnt FROM operation_logs "
            "WHERE status = 'failed' AND created_at >= ? GROUP BY op_type, stage ORDER BY cnt DESC",
            (week_ago + "T00:00:00",)
        )
        failures_by_stage = [{"op_type": r[0], "stage": r[1], "count": r[2]} for r in stage_failures]
        
        return {
            "today": {"upload": today_upload, "search": today_search, "failed": today_failed},
            "week": {"upload": week_upload, "search": week_search, "failed": week_failed},
            "failures_by_stage": failures_by_stage,
        }
    finally:
        conn.close()


@app.get("/api/admin/logs")
async def admin_logs(
    current_user: dict = Depends(get_current_user),
    op_type: str = None,
    status: str = None,
    username: str = None,
    since: str = None,
    page: int = 1,
    page_size: int = 50,
):
    """分页日志，支持筛选"""
    conn = get_monitor_conn()
    try:
        conditions, args = ["1=1"], []
        if op_type:
            conditions.append("op_type = ?")
            args.append(op_type)
        if status:
            conditions.append("status = ?")
            args.append(status)
        if username:
            conditions.append("username LIKE ?")
            args.append(f"%{username}%")
        if since:
            conditions.append("created_at >= ?")
            args.append(since)
        where = " AND ".join(conditions)
        
        total = conn.execute(f"SELECT COUNT(*) FROM operation_logs WHERE {where}", args).fetchone()[0]
        offset = (page - 1) * page_size
        rows = conn.execute(
            f"SELECT id, trace_id, created_at, op_type, stage, stage_order, user_id, username, "
            f"status, duration_ms, message, error_detail, extra FROM operation_logs WHERE {where} "
            f"ORDER BY created_at DESC LIMIT ? OFFSET ?",
            args + [page_size, offset],
        ).fetchall()
        
        logs = []
        for r in rows:
            logs.append({
                "id": r[0],
                "trace_id": r[1],
                "created_at": r[2],
                "op_type": r[3],
                "stage": r[4],
                "stage_order": r[5],
                "user_id": r[6],
                "username": r[7],
                "status": r[8],
                "duration_ms": r[9],
                "message": r[10],
                "error_detail": r[11],
                "extra": r[12],
            })
        return {"total": total, "page": page, "page_size": page_size, "logs": logs}
    finally:
        conn.close()


@app.get("/api/admin/trace/{trace_id}")
async def admin_trace(trace_id: str, current_user: dict = Depends(get_current_user)):
    """按 trace_id 查完整链路"""
    conn = get_monitor_conn()
    try:
        rows = conn.execute(
            "SELECT id, trace_id, created_at, op_type, stage, stage_order, user_id, username, "
            "status, duration_ms, message, error_detail, extra FROM operation_logs "
            "WHERE trace_id = ? ORDER BY stage_order, created_at",
            (trace_id,),
        ).fetchall()
        
        stages = []
        for r in rows:
            stages.append({
                "id": r[0],
                "trace_id": r[1],
                "created_at": r[2],
                "op_type": r[3],
                "stage": r[4],
                "stage_order": r[5],
                "user_id": r[6],
                "username": r[7],
                "status": r[8],
                "duration_ms": r[9],
                "message": r[10],
                "error_detail": r[11],
                "extra": r[12],
            })
        return {"trace_id": trace_id, "stages": stages}
    finally:
        conn.close()


@app.get("/api/admin/failures")
async def admin_failures(
    current_user: dict = Depends(get_current_user),
    stage: str = None,
    op_type: str = None,
    limit: int = 100,
):
    """失败记录列表"""
    conn = get_monitor_conn()
    try:
        conditions, args = ["status = 'failed'"], []
        if stage:
            conditions.append("stage = ?")
            args.append(stage)
        if op_type:
            conditions.append("op_type = ?")
            args.append(op_type)
        where = " AND ".join(conditions)
        rows = conn.execute(
            f"SELECT id, trace_id, created_at, op_type, stage, username, message, error_detail "
            f"FROM operation_logs WHERE {where} ORDER BY created_at DESC LIMIT ?",
            args + [limit],
        ).fetchall()
        
        failures = [
            {
                "id": r[0],
                "trace_id": r[1],
                "created_at": r[2],
                "op_type": r[3],
                "stage": r[4],
                "username": r[5],
                "message": r[6],
                "error_detail": r[7],
            }
            for r in rows
        ]
        return {"failures": failures}
    finally:
        conn.close()


# ==================== SPA 前端路由（最后注册，作为兜底） ====================

@app.get("/{rest:path}")
async def serve_spa(rest: str):
    """未匹配的路径返回前端 SPA"""
    if rest.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")
    index_path = os.path.join(frontend_dist, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "videoS API", "docs": "/docs", "frontend": "请构建 frontend 后访问"}


# ==================== 主程序入口 ====================

if __name__ == "__main__":
    import uvicorn
    Config.ensure_dirs()
    # 直接传 app 对象，兼容 PyInstaller 打包后的 exe
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
