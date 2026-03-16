# 从源图生成 Windows/macOS 图标
# 用法: .\scripts\prepare-icon.ps1 [源图路径]
# 源图支持 PNG/JPG，会自动转为正方形 PNG 后调用 tauri icon

$Root = $PSScriptRoot + "\.." | Resolve-Path
$Src = if ($args[0]) { $args[0] } else { Join-Path $Root "src-tauri\app-icon.png" }
$Dest = Join-Path $Root "src-tauri\app-icon.png"

if (-not (Test-Path $Src)) {
    Write-Host "源图不存在: $Src" -ForegroundColor Red
    Write-Host "用法: .\scripts\prepare-icon.ps1 [path/to/your-icon.png|jpg]" -ForegroundColor Gray
    exit 1
}

# 若源图不是 app-icon.png，先复制；若为 JPG 等，用 Python 转为正方形 PNG
$ext = [System.IO.Path]::GetExtension($Src).ToLower()
if ($Src -ne $Dest) {
    if ($ext -eq ".jpg" -or $ext -eq ".jpeg") {
        Write-Host "转换 JPG 为正方形 PNG..." -ForegroundColor Yellow
        $s = $Src -replace '\\', '/'; $d = $Dest -replace '\\', '/'
        python -c "from PIL import Image; img=Image.open(r'$s').convert('RGBA'); w,h=img.size; s=min(w,h); img=img.crop(((w-s)//2,(h-s)//2,(w+s)//2,(h+s)//2)); img=img.resize((1024,1024)); img.save(r'$d', 'PNG')"
    } else {
        Copy-Item $Src $Dest -Force
    }
}

Set-Location $Root
Write-Host "生成 icon.ico / icon.icns ..." -ForegroundColor Cyan
npx tauri icon src-tauri/app-icon.png
Write-Host "完成" -ForegroundColor Green
