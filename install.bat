@echo off
cd /d "%~dp0"
where py >nul 2>&1 || goto missing_python
py -3.12 -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install --upgrade pip || goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
where ollama >nul 2>&1 || goto missing_ollama
ollama pull qwen2.5:7b || goto fail
echo Setup complete. Run start.bat.
if not defined NEXORA_UNATTENDED pause
exit /b 0
:missing_python
echo Install Python 3.12 with the Python launcher.
goto fail
:missing_ollama
echo Install Ollama from https://ollama.com/download/windows and rerun the installer.
goto fail
:fail
echo Setup failed. Check the error above.
if not defined NEXORA_UNATTENDED pause
exit /b 1
