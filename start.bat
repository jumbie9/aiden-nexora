@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run install.bat first. & pause & exit /b 1)
set HOST=127.0.0.1
if not defined PORT set PORT=8000
.venv\Scripts\python.exe -c "from nexora.config import PASSWORD; print('Browser login: admin'); print('Password:', PASSWORD)"
echo Open http://127.0.0.1:%PORT% in your browser.
.venv\Scripts\python.exe main.py
pause
