# videoS - 多阶段构建
# 阶段 1: 构建前端
FROM node:20-alpine AS frontend-build

WORKDIR /build

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci 2>/dev/null || npm install

COPY frontend/ ./
RUN npm run build

# 阶段 2: 后端运行环境
FROM python:3.11-slim

WORKDIR /app

# 系统依赖：FFmpeg（视频处理）、构建工具（部分 Python 包需编译）
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 后端依赖
COPY requirements.txt requirements-local.txt* ./
RUN pip install --no-cache-dir -r requirements.txt

# 可选：本地模型（构建时加 --build-arg WITH_LOCAL_MODELS=1，镜像体积会显著增大）
ARG WITH_LOCAL_MODELS=0
RUN if [ "$WITH_LOCAL_MODELS" = "1" ] && [ -f requirements-local.txt ]; then \
    pip install --no-cache-dir -r requirements-local.txt; \
    fi

# 复制后端代码
COPY app.py auth.py config.py ./
COPY models/ models/
COPY processing/ processing/
COPY storage/ storage/
COPY monitoring/ monitoring/
COPY scripts/ scripts/

# 复制前端构建产物
COPY --from=frontend-build /build/dist ./frontend/dist

# 创建数据目录
RUN mkdir -p /app/data/videos /app/data/index /app/data/temp /app/data/exports

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
