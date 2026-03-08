# videoS

基于向量数据库和检索增强生成(RAG)技术的智能视频内容检索系统。支持通过自然语言描述快速定位视频片段。

## 功能特点

- **用户系统**：注册、登录，每个用户独立的视频索引
- **语音内容检索**：自动识别视频中的语音并转为可检索的文本
- **画面内容检索**：提取关键帧并使用AI分析画面内容
- **自然语言搜索**：使用日常语言描述即可找到相关视频片段
- **精确时间定位**：返回匹配内容的具体时间位置

## 技术架构

- **后端**：FastAPI（Python），JWT 认证，SQLite 用户存储
- **前端**：React + Vite，前后端分离
- **向量数据库**：FAISS（Facebook AI Similarity Search）
- **文本嵌入**：阿里云百炼 text-embedding-v4
- **视觉理解**：阿里云百炼 Qwen-VL
- **语音识别**：阿里云百炼 Paraformer

## 安装

### 1. 后端

```bash
cd videoS
python -m venv venv
source venv/bin/activate   # Linux/Mac
# venv\Scripts\activate   # Windows

pip install -r requirements.txt
```

### 2. 前端

```bash
cd frontend
npm install
npm run build
```

### 3. 配置 `.env`

```
DASHSCOPE_API_KEY=your-dashscope-api-key
JWT_SECRET=your-random-secret   # 生产环境务必修改
```

## 使用方法

### 启动服务

```bash
python app.py
# 或使用 systemd: sudo systemctl start videos
```

启动后：
- **前端界面**：http://127.0.0.1:8000（需先注册/登录）
- **API文档**：http://127.0.0.1:8000/docs

### 开发模式（前后端分离）

- 后端：`uvicorn app:app --reload --port 8000`
- 前端：`cd frontend && npm run dev`（代理 /api 到 8000）

### 部署流程（改完代码后执行）

**重要：改完代码不会自动部署，需手动执行以下步骤。**

1. **构建前端**：`cd frontend && npm run build`
2. **重启后端**：
   - 使用 systemd：`sudo systemctl restart videos`
   - 或手动：`pkill -f "uvicorn app:app"` 后重新启动

**一键部署**：`./scripts/deploy.sh`

### 使用流程

1. **索引构建页面**
   - 上传视频文件（支持拖拽）
   - 选择要使用的内容类型（语音/画面）
   - 点击"开始处理"
   - 等待处理完成

2. **视频检索页面**
   - 输入你想要查找的内容描述
   - 点击"搜索"
   - 查看匹配的视频片段列表

### 搜索示例

- "有人在讲话"
- "户外风景"
- "产品展示"
- "某人说了'你好'"

## API接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/stats` | 获取索引统计信息 |
| GET | `/api/videos` | 获取已索引的视频列表 |
| POST | `/api/search` | 搜索视频内容 |
| POST | `/api/upload` | 上传视频并处理 |
| GET | `/api/task/{task_id}` | 获取处理任务状态 |
| DELETE | `/api/index` | 清空索引 |

## 目录结构

```
videoS/
├── .env                    # API Key配置（不要提交到版本控制）
├── requirements.txt        # 依赖包
├── config.py              # 配置管理
├── app.py                 # FastAPI后端入口
├── static/                # 前端静态文件
│   ├── index.html         # 前端页面
│   ├── style.css          # 样式文件
│   └── app.js             # 前端逻辑
├── models/                # API封装模块
│   ├── embedding.py       # 文本嵌入
│   ├── vlm.py             # 视觉语言模型
│   └── asr.py             # 语音识别
├── processing/            # 视频处理模块
│   ├── video_processor.py # 视频处理
│   └── chunker.py         # 内容分段
├── storage/               # 存储模块
│   └── faiss_store.py     # FAISS向量存储
└── data/                  # 数据目录
    ├── videos/            # 视频文件
    ├── index/             # FAISS索引
    └── temp/              # 临时文件
```

## 配置说明

在 `config.py` 中可以调整以下参数：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| FRAME_INTERVAL_SECONDS | 5 | 关键帧提取间隔（秒） |
| MAX_FRAMES_PER_VIDEO | 200 | 每个视频最多提取的帧数 |
| EMBEDDING_DIMENSION | 1024 | 向量维度 |
| TOP_K_RESULTS | 10 | 搜索返回的结果数 |

## 注意事项

1. 视频处理时间取决于视频长度和选择的内容类型
2. 画面分析比语音识别耗时更长
3. 建议使用清晰的视频以获得更好的识别效果
4. API调用会产生费用，请注意控制使用量

## 许可证

MIT License
