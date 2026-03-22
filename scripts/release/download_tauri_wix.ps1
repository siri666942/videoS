# Tauri MSI 打包所需 WiX 工具预下载脚本
# 解决国内访问 GitHub 超时导致 MSI 打包失败的问题
# 用法: .\scripts\release\download_tauri_wix.ps1

$ErrorActionPreference = "Stop"
$WixZipUrl = "https://github.com/wixtoolset/wix3/releases/download/wix3141rtm/wix314-binaries.zip"
$MirrorUrls = @(
    "https://ghproxy.com/$WixZipUrl",
    "https://mirror.ghproxy.com/$WixZipUrl"
)
$TauriDir = Join-Path $env:USERPROFILE "AppData\Local\tauri"
$WixDestDir = Join-Path $TauriDir "WixTools314"
$TempDir = Join-Path $env:TEMP "tauri-wix-download"

Write-Host "`n=== Tauri WiX 工具预下载 ===" -ForegroundColor Cyan
Write-Host "目标目录: $WixDestDir`n" -ForegroundColor Gray

# 若已存在且非空，跳过
if (Test-Path $WixDestDir) {
    $candle = Join-Path $WixDestDir "candle.exe"
    if (Test-Path $candle) {
        Write-Host "WiX 工具已存在，跳过下载。" -ForegroundColor Green
        exit 0
    }
}

# 创建目录
if (!(Test-Path $TauriDir)) { New-Item -ItemType Directory -Path $TauriDir | Out-Null }
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $TempDir
New-Item -ItemType Directory -Path $TempDir | Out-Null
Set-Location $TempDir

$zipPath = Join-Path $TempDir "wix314-binaries.zip"
$downloaded = $false

# 尝试下载：先直连，再镜像
$urls = @($WixZipUrl) + $MirrorUrls
foreach ($url in $urls) {
    Write-Host "尝试下载: $url" -ForegroundColor Yellow
    try {
        Invoke-WebRequest -Uri $url -OutFile $zipPath -UseBasicParsing -TimeoutSec 120
        $downloaded = $true
        Write-Host "下载成功。" -ForegroundColor Green
        break
    } catch {
        Write-Host "  失败: $($_.Exception.Message)" -ForegroundColor Red
    }
}

if (-not $downloaded) {
    Write-Host "`n所有下载源均失败。可手动执行：" -ForegroundColor Red
    Write-Host "  1. 用浏览器/代理下载: $WixZipUrl" -ForegroundColor Gray
    Write-Host "  2. 解压到: $WixDestDir" -ForegroundColor Gray
    exit 1
}

# 解压并放置
Write-Host "`n解压并安装..." -ForegroundColor Yellow
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $WixDestDir
Expand-Archive -Path $zipPath -DestinationPath $TempDir -Force
# wix314-binaries.zip 解压后通常含一层子目录，Tauri 需要 WixTools314 下直接有 candle.exe 等
$candle = Get-ChildItem -Path $TempDir -Filter "candle.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
$contentDir = if ($candle) { $candle.Directory.FullName } else { $TempDir }
New-Item -ItemType Directory -Path $WixDestDir -Force | Out-Null
# 若 candle 在子目录，则把该子目录内容移入 WixTools314
if ($contentDir -ne $TempDir) {
    Get-ChildItem -Path $contentDir | Move-Item -Destination $WixDestDir -Force
} else {
    Get-ChildItem $TempDir -Exclude "wix314-binaries.zip" | Move-Item -Destination $WixDestDir -Force
}

# 清理
Set-Location $PSScriptRoot
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $TempDir
Write-Host "`n完成。可运行 npm run tauri build 进行 MSI 打包。" -ForegroundColor Green
