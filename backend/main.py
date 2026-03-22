"""FastAPI backend app entry."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api.routes.admin import router as admin_router
from backend.api.routes.auth import router as auth_router
from backend.api.routes.content import router as content_router
from backend.core.container import get_container
from backend.core.settings import get_settings
from backend.monitoring.middleware import MonitorMiddleware

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_container().initialize()
    yield


app = FastAPI(
    title=settings.app_name,
    description="基于向量数据库的智能视频内容检索系统",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.app_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(MonitorMiddleware)

app.include_router(auth_router)
app.include_router(content_router)
app.include_router(admin_router)

frontend_dist = settings.base_dir / "frontend" / "dist"
if frontend_dist.exists():
    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")


@app.get("/{rest:path}")
async def serve_spa(rest: str):
    if rest.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")
    index_path = frontend_dist / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "videoS API", "docs": "/docs", "frontend": "请构建 frontend 后访问"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host=settings.app_host, port=settings.app_port, reload=False)
