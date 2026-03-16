# videoS 可分发文件

## 直接下载（无需自己构建）

### 方式一：本地已有 zip

若你已有 `videoS-后端-Windows.zip`：

1. 解压到任意目录
2. 双击 **一键启动.vbs**（推荐，无黑窗口）
3. 或双击 **一键启动.bat**
4. 浏览器会自动打开，开始使用

### 方式二：从 GitHub Actions 获取

1. 打开本仓库 → Actions → 选择「构建可分发文件」工作流
2. 运行一次（Run workflow）
3. 完成后在 Artifacts 中下载 `videoS-可分发文件`
4. 解压得到：
   - `videoS-Windows`：后端 zip + Windows exe/msi 安装包
   - `videoS-macOS`：macOS .app 与 .dmg 安装包

### 方式三：从 Releases 获取（若有发布）

仓库 Releases 页面会附带上述文件，直接下载即可。

---

## 文件说明

| 文件 | 说明 |
|------|------|
| videoS.exe | 后端服务，需先运行 |
| 一键启动.vbs | 启动服务并打开浏览器（推荐） |
| 一键启动.bat | 同上，会显示控制台 |
| .env | 配置（JWT、API Key 等） |
| 使用说明.txt | 详细说明 |

---

## 本地构建（开发者）

### Windows

```powershell
# 后端 exe + 分发包
.\scripts\build_exe.ps1
.\scripts\pack_release.ps1

# 桌面客户端（需 Rust + Visual Studio Build Tools）
cd frontend && npm run tauri build
```

### macOS

```bash
# 依赖：Node.js、Rust (rustup)、Xcode Command Line Tools
cd frontend
npm install
npm run build
npm run tauri build
# 产物：src-tauri/target/release/bundle/dmg/*.dmg 与 .app
```
