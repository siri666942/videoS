# videoS 启动说明

本文档只记录当前仓库有效的启动方式。

## 一、环境

项目当前默认使用本地 `venv`，没有内置 conda 环境文件。

## 二、最小配置

先复制环境变量模板：

```bash
cp .env.example .env
```

至少修改这一项：

```env
AUTH_JWT_SECRET=please-change-me
```

说明：
- `MODEL_DASHSCOPE_API_KEY` 可选；不装本地模型或本地模型失败时需要
- `DB_DATABASE_URL` 可选；只有使用 PostgreSQL 才需要
- `STORAGE_QDRANT_URL` 可选；只有使用 Qdrant 才需要

## 三、安装依赖

### Linux / macOS

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如需本地模型，再执行：

```bash
python -m pip install -r requirements-local.txt
```

## 四、启动后端

### 本地默认启动

```bash
python -m backend.main
```

默认监听：

```text
http://127.0.0.1:8000
```

### 对外监听启动

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

## 五、前端

如果需要让后端直接托管前端静态文件，先构建前端：

```bash
cd frontend
npm install
npm run build
cd ..
```

然后再启动后端：

```bash
python -m backend.main
```

## 六、辅助脚本

### 一键安装

```bash
./scripts/setup/setup.sh
```

Windows：

```powershell
.\scripts\setup\setup.ps1
```

### 验证

```powershell
.\scripts\test\verify.ps1
```

### 部署脚本

```bash
./scripts/ops/deploy.sh
```
