# videoS 打包传服务器的压缩包
# 解决 PowerShell Compress-Archive 的 2GB 限制（Stream was too long）
# 用法: .\scripts\release\pack_for_server.ps1
# 输出: 上级目录的 videoS-server.zip 或 videoS-server.tar.gz

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot + "\..\.." | Resolve-Path
$ParentDir = Split-Path $Root -Parent
$DestZip = Join-Path $ParentDir "videoS-server.zip"
$DestTar = Join-Path $ParentDir "videoS-server.tar.gz"

Write-Host "`n=== videoS 打包传服务器 ===" -ForegroundColor Cyan
Write-Host "项目目录: $Root" -ForegroundColor Gray
Write-Host ""

# 排除项（减小体积，按需调整）
# 如需包含 models_cache 传服务器，不要排除 models_cache
$exclude = @(
    "frontend/node_modules",
    "frontend/src-tauri/target/debug",
    ".git"
)
# 可选：排除 target 只保留 bundle/msi，大幅减小
# $exclude += "frontend/src-tauri/target"
# 可选：排除 data 下用户数据
# $exclude += "data"

# 优先用 7-Zip（无 2GB 限制）
$7z = "C:\Program Files\7-Zip\7z.exe"
if (Test-Path $7z) {
    Write-Host "[1/2] 使用 7-Zip 压缩（无大小限制）..." -ForegroundColor Yellow
    $excludeArgs = $exclude | ForEach-Object { "-xr!videoS\$($_.Replace('/', '\'))" }
    Push-Location $ParentDir
    & $7z a -tzip -mx=5 $DestZip "videoS" @excludeArgs 2>&1 | Out-Null
    Pop-Location
    if (Test-Path $DestZip) {
        $size = (Get-Item $DestZip).Length / 1MB
        Write-Host "[2/2] 完成: $DestZip ($([math]::Round($size, 2)) MB)" -ForegroundColor Green
        exit 0
    }
}

# 备选：tar（Windows 10+ 自带，无 2GB 限制）
$tar = Get-Command tar -ErrorAction SilentlyContinue
if ($tar) {
    Write-Host "[1/2] 使用 tar 压缩（无大小限制）..." -ForegroundColor Yellow
    Push-Location $ParentDir
    tar -czvf $DestTar -C $ParentDir videoS 2>&1 | Out-Null
    Pop-Location
    if (Test-Path $DestTar) {
        $size = (Get-Item $DestTar).Length / 1MB
        Write-Host "[2/2] 完成: $DestTar ($([math]::Round($size, 2)) MB)" -ForegroundColor Green
        Write-Host "服务器解压: tar -xzvf videoS-server.tar.gz" -ForegroundColor Gray
        exit 0
    }
}

# 最后尝试 Compress-Archive（可能因超 2GB 失败）
Write-Host "[1/2] 尝试 Compress-Archive（超过 2GB 会失败）..." -ForegroundColor Yellow
try {
    Compress-Archive -Path "$Root\*" -DestinationPath $DestZip -Force
    Write-Host "[2/2] 完成: $DestZip" -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host "压缩失败: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "原因: 项目体积可能超过 2GB，PowerShell Compress-Archive 有限制。" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "解决方案:" -ForegroundColor Cyan
    Write-Host "  1. 安装 7-Zip: https://www.7-zip.org/  然后重新运行本脚本" -ForegroundColor White
    Write-Host "  2. 或排除 models_cache 后重试（不含本地模型需在服务器重新下载）" -ForegroundColor White
    Write-Host "  3. 或分卷压缩: 7z a -v2g videoS-server.7z videoS\*" -ForegroundColor White
    Write-Host ""
    exit 1
}
