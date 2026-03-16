# Tauri 包装脚本 - 自动将 MinGW (windres) 加入 PATH
# 用法: npm run tauri:win 或 npm run tauri:build
$MingwPaths = @("C:\msys64\mingw64\bin", "D:\mingw64\bin")
foreach ($p in $MingwPaths) {
    if (Test-Path (Join-Path $p "windres.exe")) { $env:PATH = "$p;$env:PATH"; break }
}
Set-Location $PSScriptRoot\..
$subcmd = if ($args.Count -gt 0) { $args -join " " } else { "build" }
Invoke-Expression "npx tauri $subcmd"
