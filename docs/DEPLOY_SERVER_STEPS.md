# videoS 服务器部署完整流程

从本机打包传服务器，到服务运行的全流程。

---

## 一、本机准备

### 1. 确保本地模型已下载

```powershell
cd c:\项目代码\videoS
.\venv\Scripts\Activate.ps1
python scripts/setup/download_models.py
```

确保 `models_cache/` 目录下有：
- `chinese-clip/`（Chinese-CLIP 模型）
- `whisper/`（faster-whisper 模型）

### 2. 打包项目（含本地模型）

PowerShell 自带的 `Compress-Archive` 有约 2GB 限制，项目+模型会超限，需用脚本：

```powershell
cd c:\项目代码\videoS
.\scripts\release\pack_for_server.ps1
```

- 若已安装 **7-Zip**：会生成 `c:\项目代码\videoS-server.zip`
- 若无 7-Zip 会尝试 **tar**：生成 `videoS-server.tar.gz`
- 若都没有且体积 < 2GB：会 fallback 到 `Compress-Archive`

若未装 7-Zip，建议安装：<https://www.7-zip.org/>

### 3. 准备 .env 模板（服务器用）

在项目根目录创建 `.env`，至少包含：

```env
AUTH_JWT_SECRET=随机字符串
MODEL_DASHSCOPE_API_KEY=sk-xxxxxxxx
```

打包脚本会包含项目中的 `.env.example`，服务器上解压后需复制为 `.env` 并填入实际值。

---

## 二、传到服务器

### 方式 A：SCP

```powershell
scp c:\项目代码\videoS-server.zip user@服务器IP:/home/user/
```

### 方式 B：其他方式

FTP、网盘、U 盘等，把 `videoS-server.zip` 或 `videoS-server.tar.gz` 传到服务器即可。

---

## 三、服务器操作

### 1. 解压

```bash
cd /home/user   # 或你放压缩包的目录
unzip videoS-server.zip
# 或
tar -xzvf videoS-server.tar.gz
```

得到 `videoS/` 目录。

### 2. 配置 .env

```bash
cd videoS
cp .env.example .env
nano .env   # 或 vim
```

必填项：
- `AUTH_JWT_SECRET`：随机字符串
- `MODEL_DASHSCOPE_API_KEY`：阿里云 API Key（本地模型失败时回退用）

可选：
- `POSTGRES_PASSWORD`：PostgreSQL 密码，不填默认 `videos`

### 3. 检查 models_cache

若本机已打包了 `models_cache`，解压后应有：
- `videoS/models_cache/chinese-clip/`
- `videoS/models_cache/whisper/`

确保这些目录存在，Docker 会挂载 `./models_cache` 到容器。

### 4. 启动 Docker

```bash
cd videoS
docker compose up -d
```

首次会构建镜像（含本地模型依赖），可能需要几分钟。

### 5. 验证

```bash
curl http://localhost:8000/docs
```

或浏览器访问 `http://服务器IP:8000`。

---

## 四、流程总览

| 步骤 | 位置 | 操作 |
|------|------|------|
| 1 | 本机 | `python scripts/setup/download_models.py` |
| 2 | 本机 | `.\scripts\release\pack_for_server.ps1` |
| 3 | 本机 | `scp videoS-server.zip user@IP:/path/` |
| 4 | 服务器 | `unzip videoS-server.zip` 或 `tar -xzvf ...` |
| 5 | 服务器 | `cd videoS`，`cp .env.example .env`，编辑 `.env` |
| 6 | 服务器 | `docker compose up -d` |
| 7 | 服务器 | 访问 `http://IP:8000` 验证 |

---

## 五、常见问题

### 压缩报错 "Stream was too long"

项目+模型超过 2GB，`Compress-Archive` 不支持。解决：安装 7-Zip 后重新运行 `.\scripts\release\pack_for_server.ps1`。

### 服务器没有 models_cache 怎么办？

若打包时排除了 `models_cache`，容器首次运行时会尝试下载。国内服务器可能因网络失败，建议在本机下载好 `models_cache` 后一起打包。

### 生产环境建议

- 使用 **HTTPS**（Nginx/Caddy 反向代理）
- 配置 **域名**（桌面 App 连接云端需填 HTTPS 地址）
- 设置强密码 `POSTGRES_PASSWORD`
