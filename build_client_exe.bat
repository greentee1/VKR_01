@echo off
cd /d "%~dp0"
if not exist ".venv\\Scripts\\python.exe" (
  echo Не найдено окружение .venv.
  pause
  exit /b 1
)
".venv\\Scripts\\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name KSZI_University --collect-all PySide6 client\\main.py
if errorlevel 1 (
  echo Сборка EXE завершилась с ошибкой.
  pause
  exit /b 1
)
echo EXE создан: dist\\KSZI_University.exe
pause
