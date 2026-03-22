# 推送代码到GitHub仓库

$Root = $PSScriptRoot + "\..\.." | Resolve-Path
Set-Location $Root

# 初始化仓库（如果还没有初始化）
if (-not (Test-Path .git)) {
    Write-Host "初始化Git仓库..."
    git init
}

# 检查并设置远程仓库
$remoteExists = git remote get-url origin 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "更新远程仓库地址..."
    git remote set-url origin https://github.com/siri666942/videoS.git
} else {
    Write-Host "添加远程仓库..."
    git remote add origin https://github.com/siri666942/videoS.git
}

# 检查当前分支
$currentBranch = git branch --show-current
if (-not $currentBranch) {
    Write-Host "创建main分支..."
    git checkout -b main
} elseif ($currentBranch -ne "main") {
    Write-Host "当前分支是 $currentBranch，切换到main分支..."
    git checkout -b main 2>$null
    if ($LASTEXITCODE -ne 0) {
        git checkout main
    }
}

# 添加所有文件
Write-Host "添加文件..."
git add .

# 检查是否有更改需要提交
$hasChanges = git diff --staged --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "提交更改..."
    git commit -m "Initial commit: 视频RAG检索工具"
} else {
    Write-Host "没有更改需要提交"
}

# 推送到GitHub
Write-Host "推送到GitHub..."
git push -u origin main

Write-Host "完成！"
