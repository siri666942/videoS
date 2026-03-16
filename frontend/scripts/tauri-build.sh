#!/usr/bin/env bash
# Tauri 构建脚本 - macOS/Linux
# 用法: ./scripts/tauri-build.sh [dev|build]
set -e
cd "$(dirname "$0")/.."
subcmd="${1:-build}"
npx tauri "$subcmd"
