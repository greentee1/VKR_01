@echo off
cd /d "%~dp0"
if not exist ".venv\\Scripts\\python.exe" (
  echo Не найдено окружение .venv. Создайте его по инструкции README.md.
  pause
  exit /b 1
)
".venv\\Scripts\\python.exe" -m uvicorn server.main:app --host 127.0.0.1 --port 8000
pause
