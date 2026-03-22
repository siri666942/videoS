# videoS 后端打包为 exe
# 用法: .\scripts\release\build_exe.ps1
# 输出: dist\videoS.exe

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot + "\..\.." | Resolve-Path
Set-Location $Root

Write-Host "`n=== videoS exe 构建 ===" -ForegroundColor Cyan

# 1. 确保前端已构建
if (-not (Test-Path "frontend\dist\index.html")) {
    Write-Host "`n[1/3] 构建前端..." -ForegroundColor Yellow
    Set-Location frontend
    npm run build
    Set-Location $Root
} else {
    Write-Host "`n[1/3] 前端 dist 已存在，跳过" -ForegroundColor Gray
}

# 2. 安装 PyInstaller
Write-Host "`n[2/3] 检查 PyInstaller..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1
pip install pyinstaller -q
if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
    & .\venv\Scripts\pyinstaller.exe --version
}

# 3. 打包
Write-Host "`n[3/3] 打包 exe..." -ForegroundColor Yellow
pyinstaller app.spec --noconfirm
if ($LASTEXITCODE -ne 0) {
    Write-Host "`n打包失败" -ForegroundColor Red
    exit 1
}

$exePath = Join-Path $Root "dist\videoS.exe"
Write-Host "`n=== 构建完成 ===" -ForegroundColor Green
Write-Host "exe 位置: $exePath" -ForegroundColor White
Write-Host "使用:" -ForegroundColor Gray
Write-Host "  1. 将 .env 复制到 dist/ 目录（与 videoS.exe 同级）" -ForegroundColor Gray
Write-Host "  2. 双击 videoS.exe 或在终端运行" -ForegroundColor Gray
Write-Host "  3. 访问 http://127.0.0.1:8000" -ForegroundColor Gray
Write-Host "  注意: 确保 8000 端口未被占用" -ForegroundColor Gray
Write-Host ""
