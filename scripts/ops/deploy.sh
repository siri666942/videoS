#!/bin/bash
# videoS - 部署脚本
# 用法: ./scripts/ops/deploy.sh  或  bash scripts/ops/deploy.sh
set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$PROJECT_ROOT"

echo "========== 1. 构建前端 =========="
cd frontend
npm run build
cd ..

echo "========== 2. 重启后端 =========="
# 默认使用 systemd：若未安装则先安装，再重启
SERVICE_FILE="/etc/systemd/system/videos.service"
if [ ! -f "$SERVICE_FILE" ]; then
  echo "安装 systemd 服务..."
  sudo cp "$PROJECT_ROOT/videos.service" "$SERVICE_FILE"
  sudo systemctl daemon-reload
  sudo systemctl enable videos
fi
pkill -f "uvicorn backend.main:app" 2>/dev/null || true
sleep 2
if sudo systemctl restart videos 2>/dev/null; then
  echo "已通过 systemd 重启 videos 服务"
else
  echo "systemd 不可用，回退到 uvicorn..."
  pkill -f "uvicorn backend.main:app" 2>/dev/null || true
  sleep 2
  (source venv/bin/activate 2>/dev/null; python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000) &
  echo "后端已在后台启动"
fi

echo ""
echo "========== 部署完成 =========="
echo "访问: http://127.0.0.1:8000"
echo "API 文档: http://127.0.0.1:8000/docs"
