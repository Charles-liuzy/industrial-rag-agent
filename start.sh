#!/usr/bin/env bash
# Industrial RAG Agent 一键启动（Git Bash / Linux / macOS）
set -e
cd "$(dirname "$0")"

PY=.venv/Scripts/python.exe
[ -f "$PY" ] || PY=.venv/bin/python
[ -f "$PY" ] || PY=python3

echo "==> 启动后端 (http://127.0.0.1:8000)"
"$PY" -m backend.main &
BACK_PID=$!
trap "kill $BACK_PID 2>/dev/null" EXIT

if [ -d frontend/node_modules ]; then
  echo "==> 启动前端 (http://127.0.0.1:5173)"
  (cd frontend && npm run dev)
else
  echo "前端依赖未安装。请先执行: cd frontend && npm install"
  echo "后端已启动，API 文档: http://127.0.0.1:8000/docs"
  wait $BACK_PID
fi
