# videoS 验证脚本 - 确保安装完整可运行
# 用法: .\scripts\test\verify.ps1
# 可选: .\scripts\test\verify.ps1 -SkipFrontend 跳过前端构建

param([switch]$SkipFrontend)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot + "\..\.." | Resolve-Path
Set-Location $Root

& .\venv\Scripts\Activate.ps1

Write-Host "`n=== videoS 验证 ===" -ForegroundColor Cyan

# 1. 本地模型
Write-Host "`n[1/4] 本地模型..." -ForegroundColor Yellow
python scripts/test/test_local_models.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "验证失败: 本地模型" -ForegroundColor Red
    exit 1
}
Write-Host "  通过" -ForegroundColor Green

# 2. App API（TestClient）
Write-Host "`n[2/4] App API（TestClient）..." -ForegroundColor Yellow
python scripts/test/test_app.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "验证失败: App API" -ForegroundColor Red
    exit 1
}
Write-Host "  通过" -ForegroundColor Green

# 3. Live 服务 + test_all
Write-Host "`n[3/4] Live 服务 + test_all..." -ForegroundColor Yellow
python scripts/test/test_live_server.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "验证失败: Live 服务" -ForegroundColor Red
    exit 1
}
Write-Host "  通过" -ForegroundColor Green

# 4. 前端构建
Write-Host "`n[4/4] 前端构建..." -ForegroundColor Yellow
if ($SkipFrontend) {
    Write-Host "  已跳过 (-SkipFrontend)" -ForegroundColor Gray
} else {
    Set-Location frontend
    npm run build
    Set-Location $Root
    if ($LASTEXITCODE -ne 0) {
        Write-Host "验证失败: 前端构建" -ForegroundColor Red
        exit 1
    }
    Write-Host "  通过" -ForegroundColor Green
}

Write-Host "`n=== 验证通过 ===" -ForegroundColor Green
Write-Host "启动: python -m backend.main" -ForegroundColor White
Write-Host "访问: http://127.0.0.1:8000`n" -ForegroundColor White
