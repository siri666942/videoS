# videoS 打包为可分发压缩包
# 用法: .\scripts\release\pack_release.ps1

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot + "\..\.." | Resolve-Path
$ReleaseDir = Join-Path $Root "release"

Write-Host "`n=== videoS 打包发布 ===" -ForegroundColor Cyan

# 1. 确保后端 exe 存在
$exePath = Join-Path $Root "dist\videoS.exe"
if (-not (Test-Path $exePath)) {
    Write-Host "[1/3] 构建后端 exe..." -ForegroundColor Yellow
    & .\scripts\release\build_exe.ps1
    if (-not (Test-Path $exePath)) {
        Write-Host "构建失败" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[1/3] 后端 exe 已存在" -ForegroundColor Gray
}

# 2. 准备发布目录
$backendDir = Join-Path $ReleaseDir "videoS-后端"
New-Item -ItemType Directory -Force -Path $backendDir | Out-Null
Copy-Item $exePath $backendDir -Force
Copy-Item (Join-Path $Root ".env.example") $backendDir -Force
Copy-Item (Join-Path $ReleaseDir "videoS-后端\使用说明.txt") $backendDir -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $ReleaseDir "videoS-后端\一键启动.vbs") $backendDir -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $ReleaseDir "videoS-后端\一键启动.bat") $backendDir -Force -ErrorAction SilentlyContinue
# 生成默认 .env（开箱即用，含随机 JWT_SECRET）
$jwt = -join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object { [char]$_ })
"JWT_SECRET=$jwt`n# DASHSCOPE_API_KEY=  # 本地模型失败时可填阿里云 Key" | Out-File (Join-Path $backendDir ".env") -Encoding utf8
Write-Host "[2/3] 后端分发包就绪: $backendDir" -ForegroundColor Green

# 3. 压缩
$zipPath = Join-Path $ReleaseDir "videoS-后端-Windows.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Compress-Archive -Path "$backendDir\*" -DestinationPath $zipPath -Force
Write-Host "[3/3] 已生成: $zipPath" -ForegroundColor Green

Write-Host "`n=== 完成 ===" -ForegroundColor Green
Write-Host "可分发文件: $zipPath" -ForegroundColor White
Write-Host ""
