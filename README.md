# videoS

基于向量数据库和 RAG 技术的智能视频内容检索系统。支持通过自然语言描述快速定位视频片段，可部署为网页版或桌面 App。

---

## 目录

- [功能特点](#功能特点)
- [技术架构](#技术架构)
- [本地测试](#本地测试)
- [网页版](#网页版)
- [桌面 App](#桌面-app)
- [服务器部署](#服务器部署)
- [项目结构](#项目结构)
- [API 接口](#api-接口)
- [配置说明](#配置说明)
- [常见问题](#常见问题)
- [许可证](#许可证)

---

## 功能特点


| 功能         | 说明                                |
| ---------- | --------------------------------- |
| **用户系统**   | 注册、登录，每个用户独立的视频索引                 |
| **语音检索**   | 自动识别视频中的语音并转为可检索的文本               |
| **画面检索**   | 提取关键帧，使用 AI 分析画面内容                |
| **自然语言搜索** | 使用日常语言描述即可找到相关片段                  |
| **精确时间定位** | 返回匹配内容的具体时间位置                     |
| **多文件上传**  | 支持批量选择、拖拽上传，并发处理（默认 2 个同时）        |
| **本地模型优先** | Embedding、ASR 优先使用本地模型，失败自动回退 API |


---

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                        客户端层                               │
│  网页版 (React + Vite)  │  桌面 App (Tauri 2)                 │
└─────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI 后端                             │
│  JWT 认证 · 多文件上传 · 流式写入 · 后台任务                   │
└─────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
┌───────────────┐         ┌───────────────┐         ┌───────────────┐
│ Embedding     │         │ ASR           │         │ FAISS 向量库   │
│ 本地 CLIP     │         │ 本地 Whisper  │         │ 按用户隔离     │
│ ↓ API 回退    │         │ ↓ API 回退    │         │               │
└───────────────┘         └───────────────┘         └───────────────┘
```


| 组件        | 技术选型                                        |
| --------- | ------------------------------------------- |
| 后端        | FastAPI，JWT，SQLite（用户），uvicorn              |
| 前端        | React 18，Vite 5，Tailwind CSS，Framer Motion  |
| 向量库       | FAISS（Facebook AI Similarity Search）        |
| Embedding | 本地 Chinese-CLIP ViT-H-14（1024 维）→ API 回退    |
| ASR       | 本地 faster-whisper small → API Paraformer 回退 |
| 桌面端       | Tauri 2，Rust                                |


---

## 本地测试

本地快速跑通，验证功能。

### 环境要求

- Python 3.11+
- Node.js 18+
- （可选）本地模型需约 2GB 磁盘，可加 `-NoLocalModels` / `--no-local-models` 跳过

### 一键安装

```bash
# Windows
.\scripts\setup.ps1

# Linux/Mac
chmod +x scripts/setup.sh && ./scripts/setup.sh
```

可选参数：
- `-NoLocalModels` / `--no-local-models`：不装 Chinese-CLIP、faster-whisper，全程用 API（需配置 `DASHSCOPE_API_KEY`）
- `-SkipFrontend` / `--skip-frontend`：只装后端，适合仅调 API

### 配置 .env

首次运行会交互式生成 `.env`：

| 变量 | 必填 | 说明 |
|------|------|------|
| JWT_SECRET | ✓ | 自动生成 |
| DASHSCOPE_API_KEY | - | 纯本地可留空；本地模型失败时用于 API 回退 |
| DATABASE_URL | - | 不配则用 SQLite + 内存任务 |
| QDRANT_URL | - | 不配则用 FAISS 本地向量 |

### 启动与验证

```bash
# 1. 激活虚拟环境（若未激活）
# Windows: .\venv\Scripts\Activate.ps1
# Linux/Mac: source venv/bin/activate

# 2. 可选：验证安装
#    .\scripts\verify.ps1          # 完整验证（本地模型+App+Live+前端）
#    .\scripts\verify.ps1 -SkipFrontend   # 跳过前端
#    或 python scripts/test_local_models.py

# 3. 启动服务
python app.py
```

浏览器访问 [http://127.0.0.1:8000](http://127.0.0.1:8000)，注册账号后上传视频、处理、搜索即可。

---

## 网页版

在浏览器里用，前后端一体，本地运行。若已完成「本地测试」一键安装，可直接：

```bash
python app.py
```

外网访问：`uvicorn app:app --host 0.0.0.0 --port 8000`

使用流程：上传视频（多选、拖拽）→ 选语音/画面 → 开始处理 → 自然语言搜索（如「户外风景」「有人在讲话」）

---

## 桌面 App

独立的桌面客户端，连后端 API 用。需要先有后端（本地网页版或云端）。

### 1. 先启动后端

本地：完成「[本地测试](#本地测试)」安装后运行 `python app.py`。  
云端：按「[服务器部署](#服务器部署)」或 [docs/DEPLOY_CLOUD.md](docs/DEPLOY_CLOUD.md) 部署。

### 2. 打包或运行 App

```bash
cd frontend
npm install
npm run tauri:dev      # 开发模式运行
# 或
npm run tauri:build    # 打包成安装包
```

- **Windows**：需 Rust + Visual Studio Build Tools，产物为 exe/msi
- **macOS**：需 Rust + Xcode Command Line Tools，产物为 .app 与 .dmg

### 3. 配置后端地址

首次启动会提示输入后端地址：
- 本地后端：`http://127.0.0.1:8000`
- 云端：`https://你的域名`

### 4. 使用

和网页版一样：上传视频 → 处理 → 搜索。

---

## 可分发包下载

已构建好的 exe 位于 `release/` 目录，可直接分发给他人使用：

```powershell
.\scripts\pack_release.ps1   # 生成 release/videoS-后端-Windows.zip
```

解压后双击 **一键启动.vbs** 即可使用（自动启动服务并打开浏览器）。详见 [release/README-下载说明.md](release/README-下载说明.md)。

---

## 服务器部署

### 方式一：Docker（推荐）

适合生产环境，自动拉起 PostgreSQL、Qdrant 及后端，数据持久化。

```bash
# 1. 配置 .env（必填：DASHSCOPE_API_KEY、JWT_SECRET；可选：POSTGRES_PASSWORD）
# 2. 构建并启动
docker compose up -d

# 访问 http://localhost:8000
# PostgreSQL: 5432，Qdrant: 6333，数据卷自动挂载
```

**可选：启用本地模型**（减小 API 调用，镜像体积显著增大）  
编辑 `docker-compose.yml`，取消 `build.args` 中 `WITH_LOCAL_MODELS` 的注释后：

```bash
docker compose build --no-cache && docker compose up -d
```

### 方式二：exe 单文件（Windows）

后端可打包为单文件 exe，无需安装 Python：

```powershell
.\scripts\build_exe.ps1
```

输出：`dist\videoS.exe`。将 `.env` 放于 exe 同目录，运行后访问 http://127.0.0.1:8000。

### 方式三：传统部署（systemd）

适合已有 Python 环境的 Linux 服务器。

**1. 安装依赖**

```bash
./scripts/setup.sh --no-local-models   # 或按需不加该参数
```

**2. 配置 systemd**

```bash
# 复制并编辑 videos.service（修改 User、WorkingDirectory 等）
sudo cp videos.service /etc/systemd/system/
sudo nano /etc/systemd/system/videos.service   # 调整路径、用户

sudo systemctl daemon-reload
sudo systemctl enable videos
sudo systemctl start videos
```

**3. 更新部署**

```bash
./scripts/deploy.sh   # 构建前端 → 重启 videos 服务
```

### 生产环境建议

- **HTTPS**：生产必须使用 HTTPS，桌面 App 需 HTTPS 才能正常连接
- **反向代理**：推荐 Nginx/Caddy 做 SSL 终止、大文件上传（`client_max_body_size 500M`）
- **CORS**：将 `allow_origins` 改为具体域名列表

详见 [docs/DEPLOY_CLOUD.md](docs/DEPLOY_CLOUD.md)。

---

## 项目结构

```
videoS/
├── app.py                 # FastAPI 入口
├── app.spec               # PyInstaller 打包配置（exe）
├── auth.py                # 用户认证、JWT
├── config.py              # 配置管理
├── requirements.txt       # 后端依赖
├── requirements-local.txt # 本地模型依赖（可选）
├── Dockerfile             # Docker 镜像构建
├── docker-compose.yml     # Docker Compose 编排
├── .dockerignore          # Docker 构建忽略
├── videos.service         # systemd 服务
│
├── models/                # 模型封装
│   ├── embedding.py       # 多模态嵌入（本地 CLIP + API 回退）
│   ├── vlm.py             # 视觉语言模型（画面描述）
│   └── asr.py             # 语音识别（本地 Whisper + API 回退）
│
├── processing/            # 视频处理
│   ├── video_processor.py # 帧提取、音频分离
│   └── chunker.py         # 内容分段
│
├── storage/               # 存储
│   ├── faiss_store.py     # FAISS 向量索引（默认）
│   └── qdrant_store.py    # Qdrant 向量索引（可选）
│
├── monitoring/            # 监控与日志
│   ├── db.py
│   ├── logger.py
│   └── middleware.py
│
├── frontend/              # React 前端
│   ├── src/
│   │   ├── api/           # API 客户端（支持动态 API 根地址）
│   │   ├── components/    # 组件（UploadTab、SearchTab、SettingsTab 等）
│   │   ├── context/      # ApiConfigContext、AuthContext
│   │   ├── pages/        # Login、Register、Main、Monitor、ServerConfig
│   │   └── main.jsx
│   ├── src-tauri/         # Tauri 2 桌面应用
│   └── dist/              # 构建产物
│
├── scripts/
│   ├── setup.ps1          # Windows 一键安装
│   ├── setup.sh           # Linux/Mac 一键安装
│   ├── verify.ps1         # 验证安装（本地模型+App+Live+前端）
│   ├── build_exe.ps1      # 打包后端为 exe（PyInstaller）
│   ├── test_full.ps1      # 全量测试（Live 服务 + test_all）
│   ├── init_env.py        # 交互式生成 .env
│   ├── download_models.py # 下载本地模型
│   ├── test_local_models.py # 测试本地模型
│   ├── test_app.py        # App API 测试（TestClient，无需服务）
│   ├── test_all.py        # 功能测试（需服务运行）
│   ├── test_live_server.py # Live 服务测试（自动启停 + test_all）
│   └── deploy.sh          # 部署脚本
│
├── docs/
│   └── DEPLOY_CLOUD.md    # 云端部署说明
│
├── dist/                  # exe 输出目录（build_exe.ps1 生成）
└── data/                  # 运行时数据（勿提交）
    ├── videos/            # 按用户存储视频
    ├── index/             # FAISS 索引
    ├── temp/              # 临时文件
    ├── exports/           # 导出片段
    ├── users.db           # 用户数据库
    └── monitor.db         # 监控数据
```

---

## API 接口


| 方法     | 路径                        | 说明                           |
| ------ | ------------------------- | ---------------------------- |
| POST   | `/api/auth/register`      | 用户注册                         |
| POST   | `/api/auth/login`         | 用户登录                         |
| GET    | `/api/auth/me`            | 获取当前用户                       |
| GET    | `/api/stats`              | 索引统计                         |
| GET    | `/api/videos`             | 已索引视频列表                      |
| POST   | `/api/search`             | 搜索视频内容                       |
| POST   | `/api/upload`             | 上传视频并处理（支持 `file` 或 `files`） |
| GET    | `/api/task/{task_id}`     | 获取处理任务状态                     |
| DELETE | `/api/index`              | 清空索引                         |
| GET    | `/api/video/{video_name}` | 获取视频预览 URL                   |
| POST   | `/api/export-clip`        | 导出视频片段                       |


所有受保护接口需在 Header 中携带：`Authorization: Bearer <token>`。

---

## 配置说明

`config.py` 中可调整：


| 参数                     | 默认值      | 说明                  |
| ---------------------- | -------- | ------------------- |
| FRAME_INTERVAL_SECONDS | 5        | 关键帧提取间隔（秒）          |
| MAX_FRAMES_PER_VIDEO   | 200      | 每视频最多提取帧数           |
| EMBEDDING_DIMENSION    | 1024     | 向量维度                |
| TOP_K_RESULTS          | 10       | 搜索返回结果数             |
| WHISPER_MODEL_SIZE     | small    | faster-whisper 模型大小 |
| CHINESE_CLIP_MODEL     | ViT-H-14 | Chinese-CLIP 模型     |


---

## 常见问题

**1. 测试本地模型时报错「API 回退需要配置 DASHSCOPE_API_KEY」**  
→ 在 `.env` 中配置 `DASHSCOPE_API_KEY`。本地模型未装或失败时会回退 API。

**2. Windows 上 cn-clip 安装失败（lmdb 需 CFFI）**  
→ setup.ps1 已内置处理：设置 `LMDB_PURE=1` 与 `LMDB_FORCE_CFFI=1` 后安装 `lmdb==1.3.0`。若仍失败，可仅安装 `pip install faster-whisper torch`，Embedding 会回退 API。

**3. npm install 网络错误**  
→ 检查 `frontend/.npmrc` 中的 proxy 设置，或改为官方 registry。

**4. 视频处理很慢**  
→ 画面分析比语音识别耗时更长；可适当增大 `FRAME_INTERVAL_SECONDS` 减少帧数。

**5. 桌面 App 无法连接后端**  
→ 确认后端地址正确、CORS 允许 `tauri://localhost`，生产环境需 HTTPS。详见 [docs/DEPLOY_CLOUD.md](docs/DEPLOY_CLOUD.md)。

---

## 许可证

MIT License