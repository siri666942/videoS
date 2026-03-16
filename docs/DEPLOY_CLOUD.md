# videoS 云端部署说明

本文档说明如何将 videoS 后端部署到云服务器，供桌面 App 和网页版客户端连接。

## 一、CORS 配置

桌面 App 使用 Tauri 时，WebView 的 Origin 为 `tauri://localhost` 或类似值。若同时提供网页版，需允许以下来源：

在 `app.py` 中，当前 CORS 配置为：

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发时可放宽，生产建议指定域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**生产环境建议**：将 `allow_origins` 改为具体列表，例如：

```python
allow_origins=[
    "https://your-frontend.example.com",  # 网页版域名
    "tauri://localhost",                   # 桌面 App 开发
    "http://localhost:5173",               # 本地开发
],
```

## 二、HTTPS

生产环境 **必须使用 HTTPS**，否则：

- 桌面 App 可能无法请求 HTTP 接口（部分环境限制混合内容）
- 浏览器对非 HTTPS 限制更严格

可通过反向代理（Nginx/Caddy）配置 SSL 证书。

## 三、反向代理（Nginx 示例）

将 Nginx 置于 uvicorn 前方，负责 SSL 终止、静态资源和 API 代理。

### 1. 安装 Nginx 与 SSL 证书

使用 Let's Encrypt 或云厂商提供的证书。

### 2. 配置示例

```nginx
server {
    listen 443 ssl http2;
    server_name api.videos.example.com;

    ssl_certificate     /path/to/fullchain.pem;
    ssl_certificate_key /path/to/privkey.pem;

    client_max_body_size 500M;   # 视频上传需较大限制

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 600s;   # 视频处理可能较慢
        proxy_send_timeout 600s;
    }
}
```

### 3. 视频流与大文件

`/api/video-stream` 和 `/api/download` 返回大文件时，可调整缓冲与超时：

```nginx
proxy_buffering off;           # 流式传输
proxy_request_buffering off;
```

## 四、Caddy 配置示例

```caddy
api.videos.example.com {
    reverse_proxy 127.0.0.1:8000
    request_body {
        max_size 500MB
    }
}
```

Caddy 会自动申请与续期 Let's Encrypt 证书。

## 五、环境变量

在服务器上配置 `.env`：

```
DASHSCOPE_API_KEY=your-dashscope-api-key
JWT_SECRET=your-random-secret-for-production
```

确保 `JWT_SECRET` 在生产环境使用强随机值。

## 六、启动后端

```bash
# 使用 systemd
sudo systemctl start videos
# 或
uvicorn app:app --host 0.0.0.0 --port 8000
```

## 七、桌面 App 连接

1. 启动桌面 App（`npm run tauri:dev` 或已打包应用）
2. 首次启动会进入「服务器配置」页，输入 API 根地址，如：`https://api.videos.example.com`
3. 保存后即可登录并使用

## 八、端到端验证

完成部署后，按以下步骤验证：

1. **打包桌面 App**：
   ```bash
   cd frontend
   npm install
   npm run tauri:build
   ```
2. 运行生成的安装包（Windows: `bundle/msi/`；macOS: `bundle/dmg/` 或 `.app`）
3. 首次启动应进入「服务器配置」页，输入 `https://your-api-domain.com`
4. 保存后跳转登录，完成登录、上传视频、搜索、播放、导出片段

若未安装 Rust，需先安装：<https://rustup.rs/>

## 九、故障排查

| 现象 | 可能原因 |
|------|----------|
| CORS 错误 | 检查 `allow_origins` 是否包含客户端 Origin |
| 上传失败 | 检查 Nginx `client_max_body_size` |
| 视频加载慢/超时 | 检查 `proxy_read_timeout` |
| 401 未授权 | 检查 JWT 配置与 token 有效性 |
| 桌面 App 打包失败 | 确认已安装 Rust（rustup.rs），`npm install` 已成功 |
