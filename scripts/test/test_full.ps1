# videoS 全量测试 - 含启动服务 + HTTP API 测试
# 用法: .\scripts\test\test_full.ps1

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot + "\..\.." | Resolve-Path
Set-Location $Root

& .\venv\Scripts\Activate.ps1

Write-Host "`n=== videoS 全量测试（含 live 服务）===" -ForegroundColor Cyan
python scripts/test/test_live_server.py
if ($LASTEXITCODE -ne 0) { exit 1 }
Write-Host "`n=== 全量测试通过 ===" -ForegroundColor Green
