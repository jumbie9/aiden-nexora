@echo off
setlocal
cd /d "%~dp0"
echo ==== Python ====
py -3.12 --version
echo ==== NVIDIA driver and GPU ====
nvidia-smi
echo ==== Ollama ====
ollama --version
ollama list
echo ==== Local Ollama API ====
curl.exe --max-time 5 -s http://127.0.0.1:11434/api/tags
echo.
echo ==== Python application dependencies ====
if not exist .venv\Scripts\python.exe goto missing
.venv\Scripts\python.exe -c "import fastapi,uvicorn,httpx; print('Core imports OK')"
.venv\Scripts\python.exe -c "import torch,diffusers,peft; print('CUDA available:',torch.cuda.is_available()); print('PyTorch CUDA:',torch.version.cuda); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'No CUDA device')"
echo ==== Optional sandbox ====
docker --version
docker info --format "{{.OSType}}"
goto end
:missing
echo No virtual environment: run install_complete.bat first.
:end
echo Diagnostics complete. Review each result above; Docker is optional.
pause
