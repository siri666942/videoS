#!/bin/bash
# videoS 一键安装脚本 (Linux/Mac)
# 用法: ./scripts/setup/setup.sh [--no-local-models] [--skip-frontend]
#  默认安装本地模型；--no-local-models 跳过
#  --skip-frontend: 跳过前端构建

set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
NO_LOCAL_MODELS=false
SKIP_FRONTEND=false

for arg in "$@"; do
  case $arg in
    --no-local-models) NO_LOCAL_MODELS=true ;;
    --skip-frontend) SKIP_FRONTEND=true ;;
  esac
done

echo ""
echo "=== videoS 安装 ==="

cd "$ROOT"

# 1. 后端
echo ""
echo "[1/4] 后端环境..."
if [ ! -d venv ]; then
  python3 -m venv venv
  echo "  已创建 venv"
fi
source venv/bin/activate
pip install -q -r requirements.txt
echo "  后端依赖完成"

# 2. .env
echo ""
echo "[2/4] 配置 .env"
if [ ! -f .env ]; then
  python scripts/setup/init_env.py
else
  echo "  .env 已存在，跳过"
fi

# 3. 本地模型（默认安装）
echo ""
if ! $NO_LOCAL_MODELS; then
  echo "[3/4] 本地模型..."
  pip install -q -r requirements-local.txt
  python scripts/setup/download_models.py
  python scripts/test/test_local_models.py
else
  echo "[3/4] 本地模型 - 已跳过 (--no-local-models)"
fi

# 4. 前端
echo ""
echo "[4/4] 前端..."
if $SKIP_FRONTEND; then
  echo "  已跳过 (--skip-frontend)"
else
  cd frontend
  npm install --silent 2>/dev/null || npm install
  npm run build
  cd "$ROOT"
  echo "  前端构建完成"
fi

echo ""
echo "=== 安装完成 ==="
echo "启动: python -m backend.main"
echo "访问: http://127.0.0.1:8000"
echo ""
