@echo off
cd /d %~dp0
set PY=.venv\Scripts\python.exe
if not exist %PY% set PY=python
start "Industrial RAG Backend" %PY% -m backend.main
if exist frontend\node_modules (
  cd frontend
  start "Industrial RAG Frontend" npm run dev
  echo Backend: http://127.0.0.1:8000   Frontend: http://127.0.0.1:5173
) else (
  echo Backend: http://127.0.0.1:8000  (API docs: /docs)
  echo 前端依赖未安装，请先执行: cd frontend ^&^& npm install
)
pause
