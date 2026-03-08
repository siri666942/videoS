"""
videoS - FastAPI后端
提供视频索引构建和检索功能的REST API
前后端分离，支持用户登录与按用户隔离数据
"""
import os
import sys
import shutil
import uuid
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks, Depends
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from auth import (
    init_db,
    get_current_user,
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
from models.embedding import EmbeddingModel
from models.vlm import VLMModel
from models.asr import ASRModel
from processing.video_processor import VideoProcessor
from processing.chunker import ContentChunker, ContentChunk
from storage.faiss_store import FAISSStore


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
_store: Optional[FAISSStore] = None

# 处理任务状态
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


def get_store(user_id: str) -> FAISSStore:
    """获取用户专属的FAISS存储"""
    store = FAISSStore(user_id=user_id)
    store.load()
    return store


# ==================== 应用生命周期 ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    Config.ensure_dirs()
    init_db()
    print("videoS 已启动 (前后端分离)")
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

# 前端静态文件（React 构建产物）
frontend_dist = os.path.join(os.path.dirname(__file__), "frontend", "dist")
if os.path.exists(frontend_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")


# ==================== 认证路由（公开） ====================

@app.post("/api/auth/register", response_model=TokenResponse)
async def register(data: UserCreate):
    """用户注册"""
    if not data.username or len(data.username) < 2:
        raise HTTPException(status_code=400, detail="用户名至少2个字符")
    if not data.password or len(data.password) < 6:
        raise HTTPException(status_code=400, detail="密码至少6个字符")
    user = create_user(data.username, data.password)
    Config.ensure_user_dirs(user["id"])
    token = create_access_token(user["id"], user["username"])
    return TokenResponse(
        access_token=token,
        user={"id": user["id"], "username": user["username"]},
    )


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(data: UserLogin):
    """用户登录"""
    # 测试快捷方式：用户名 y，密码留空，直接放行（用于快速测试 UI）
    if data.username == "y" and (not data.password or not str(data.password).strip()):
        user = get_user_by_username("y")
        if not user:
            user = create_user("y", "test")
        token = create_access_token(user["id"], user["username"])
        return TokenResponse(
            access_token=token,
            user={"id": user["id"], "username": user["username"]},
        )
    user = verify_user(data.username, data.password)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = create_access_token(user["id"], user["username"])
    return TokenResponse(
        access_token=token,
        user={"id": user["id"], "username": user["username"]},
    )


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
    request: SearchRequest,
    current_user: dict = Depends(get_current_user)
) -> SearchResponse:
    """搜索视频内容"""
    if not request.query.strip():
        return SearchResponse(
            success=False,
            message="请输入搜索内容",
            results=[]
        )
    
    store = get_store(current_user["id"])
    if store.index is None or store.index.ntotal == 0:
        return SearchResponse(
            success=False,
            message="索引为空，请先上传并处理视频",
            results=[]
        )
    
    try:
        # 生成查询向量
        embedding_model = get_embedding_model()
        query_embedding = embedding_model.embed_text(request.query)
        
        # 搜索
        results = store.search(query_embedding, top_k=request.top_k)
        
        if not results:
            return SearchResponse(
                success=True,
                message="未找到匹配的内容",
                results=[]
            )
        
        # 构建结果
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
        return SearchResponse(
            success=False,
            message=f"搜索失败: {str(e)}",
            results=[]
        )


@app.post("/api/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    file: UploadFile = File(...),
    use_audio: bool = Form(True),
    use_visual: bool = Form(True)
):
    """
    上传视频并开始处理
    返回任务ID，可用于查询处理进度
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="请选择视频文件")
    
    if not use_audio and not use_visual:
        raise HTTPException(status_code=400, detail="请至少选择一种内容类型")
    
    task_id = str(uuid.uuid4())
    user_dirs = Config.get_user_dirs(current_user["id"])
    Config.ensure_user_dirs(current_user["id"])
    
    video_filename = f"{task_id}_{file.filename}"
    video_path = os.path.join(user_dirs["videos"], video_filename)
    
    with open(video_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    task_key = f"{current_user['id']}:{task_id}"
    processing_tasks[task_key] = {
        "status": "pending",
        "progress": 0,
        "message": "等待处理...",
        "video_name": file.filename,
        "video_path": video_path
    }
    
    background_tasks.add_task(
        process_video_task,
        current_user["id"],
        task_id,
        task_key,
        video_path,
        file.filename,
        use_audio,
        use_visual
    )
    
    return {"task_id": task_id, "message": "视频已上传，开始处理"}


@app.get("/api/task/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: dict = Depends(get_current_user)
) -> ProcessingStatus:
    """获取处理任务状态"""
    task_key = f"{current_user['id']}:{task_id}"
    if task_key not in processing_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = processing_tasks[task_key]
    return ProcessingStatus(
        task_id=task_id,
        status=task["status"],
        progress=task["progress"],
        message=task["message"]
    )


@app.delete("/api/index")
async def clear_index(
    current_user: dict = Depends(get_current_user)
):
    """清空索引"""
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
    current_user: dict = Depends(get_current_user),
    video_name: str = Form(...),
    start_time: float = Form(...),
    end_time: float = Form(...)
):
    """导出视频片段"""
    from moviepy import VideoFileClip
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
        raise HTTPException(status_code=404, detail="视频文件不存在")
    
    try:
        clip_id = str(uuid.uuid4())[:8]
        export_filename = f"clip_{clip_id}_{start_time:.0f}s-{end_time:.0f}s.mp4"
        export_path = os.path.join(exports_dir, export_filename)
        
        # 使用moviepy裁剪视频
        video = VideoFileClip(video_path)
        
        # 确保时间范围有效
        start_time = max(0, start_time)
        end_time = min(end_time, video.duration)
        
        # 裁剪并保存
        clip = video.subclipped(start_time, end_time)
        clip.write_videofile(
            export_path,
            codec='libx264',
            audio_codec='aac'
        )
        
        # 关闭资源
        clip.close()
        video.close()
        
        dl_token = create_download_token(current_user["id"], export_filename)
        return {
            "success": True,
            "download_url": f"/api/download?t={dl_token}&f={export_filename}",
            "filename": export_filename
        }
    except Exception as e:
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

def process_video_task(
    user_id: str,
    task_id: str,
    task_key: str,
    video_path: str,
    video_name: str,
    use_audio: bool,
    use_visual: bool
):
    """后台处理视频任务"""
    try:
        task = processing_tasks[task_key]
        task["status"] = "processing"
        task["progress"] = 5
        task["message"] = "正在处理视频..."
        
        user_dirs = Config.get_user_dirs(user_id)
        video_processor = VideoProcessor(temp_dir=user_dirs["temp"])
        processed_video = video_processor.process_video(video_path)
        
        task["progress"] = 20
        task["message"] = f"视频处理完成，时长 {processed_video.duration:.1f}秒"
        
        all_chunks = []
        chunker = get_chunker()
        
        # 2. 处理语音内容
        if use_audio and processed_video.audio_path:
            task["progress"] = 25
            task["message"] = "正在进行语音识别..."
            
            try:
                asr_model = get_asr_model()
                transcription = asr_model.transcribe_file(processed_video.audio_path)
                audio_chunks = chunker.create_audio_chunks(processed_video, transcription)
                all_chunks.extend(audio_chunks)
                
                task["progress"] = 40
                task["message"] = f"语音识别完成，生成 {len(audio_chunks)} 个片段"
            except Exception as e:
                print(f"语音识别失败: {e}")
                task["message"] = f"语音识别失败: {str(e)}"
        
        # 3. 处理画面内容
        if use_visual and processed_video.frames:
            task["progress"] = 45
            task["message"] = "正在分析画面内容..."
            
            vlm_model = get_vlm_model()
            frame_descriptions = []
            
            total_frames = len(processed_video.frames)
            for i, frame in enumerate(processed_video.frames):
                progress = 45 + int(40 * (i / total_frames))
                task["progress"] = progress
                task["message"] = f"分析画面 {i+1}/{total_frames}..."
                
                try:
                    description = vlm_model.describe_image_brief(frame.image_path)
                    frame_descriptions.append({
                        "frame": frame,
                        "description": description
                    })
                except Exception as e:
                    print(f"画面分析失败 (帧 {i}): {e}")
            
            visual_chunks = chunker.create_visual_chunks(processed_video, frame_descriptions)
            all_chunks.extend(visual_chunks)
            
            task["progress"] = 85
            task["message"] = f"画面分析完成，生成 {len(visual_chunks)} 个片段"
        
        if not all_chunks:
            task["status"] = "failed"
            task["progress"] = 100
            task["message"] = "未能从视频中提取任何内容"
            return
        
        # 4. 生成向量
        task["progress"] = 88
        task["message"] = "正在生成向量..."
        
        embedding_model = get_embedding_model()
        texts = [chunk.text for chunk in all_chunks]
        embeddings = embedding_model.embed_texts(texts)
        
        # 5. 添加到索引
        task["progress"] = 95
        task["message"] = "正在保存索引..."
        
        store = get_store(user_id)
        if store.index is None:
            store.create_index()
        
        store.add_chunks(all_chunks, embeddings)
        store.save()
        
        # 6. 清理临时文件
        video_processor.cleanup_temp_files(processed_video)
        
        # 完成
        task["status"] = "completed"
        task["progress"] = 100
        task["message"] = f"处理完成！生成 {len(all_chunks)} 个片段"
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        processing_tasks[task_key]["status"] = "failed"
        processing_tasks[task_key]["progress"] = 100
        processing_tasks[task_key]["message"] = f"处理失败: {str(e)}"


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
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
