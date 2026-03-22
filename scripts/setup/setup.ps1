# videoS 一键安装脚本 (Windows)
# 用法: .\scripts\setup\setup.ps1  [-NoLocalModels] [-SkipFrontend]
#  默认安装本地模型；-NoLocalModels 跳过
#  -SkipFrontend: 跳过前端构建（仅后端）

param(
    [switch]$NoLocalModels,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot + "\..\.." | Resolve-Path

Write-Host "`n=== videoS 安装 ===" -ForegroundColor Cyan
Set-Location $Root

# 1. 后端
Write-Host "`n[1/4] 后端环境..." -ForegroundColor Yellow
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "  已创建 venv"
}
& .\venv\Scripts\Activate.ps1
pip install -q -r requirements.txt
Write-Host "  后端依赖完成"

# 2. .env
Write-Host "`n[2/4] 配置 .env" -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    python scripts/setup/init_env.py
} else {
    Write-Host "  .env 已存在，跳过"
}

# 3. 本地模型（默认安装）
if (-not $NoLocalModels) {
    Write-Host "`n[3/4] 本地模型..." -ForegroundColor Yellow
    # Windows 上 cn-clip 依赖 lmdb==1.3.0，从源码构建需 Visual C++；用 LMDB_PURE=1+LMDB_FORCE_CFFI=1 跳过 C 扩展，纯 CFFI 实现
    if ($env:OS -match "Windows") {
        $env:LMDB_PURE = "1"
        $env:LMDB_FORCE_CFFI = "1"
        pip install -q lmdb==1.3.0
    }
    pip install -q -r requirements-local.txt
    python scripts/setup/download_models.py
    python scripts/test/test_local_models.py
} else {
    Write-Host "`n[3/4] 本地模型 - 已跳过 (-NoLocalModels)" -ForegroundColor Gray
}

# 4. 前端
Write-Host "`n[4/4] 前端..." -ForegroundColor Yellow
if ($SkipFrontend) {
    Write-Host "  已跳过 (-SkipFrontend)"
} else {
    Set-Location frontend
    npm install --silent 2>$null
    npm run build
    Set-Location $Root
    Write-Host "  前端构建完成"
}

Write-Host "`n=== 安装完成 ===" -ForegroundColor Green
Write-Host "启动: python -m backend.main" -ForegroundColor White
Write-Host "访问: http://127.0.0.1:8000`n" -ForegroundColor White
