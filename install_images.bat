@echo off
cd /d "%~dp0"
echo Use a current NVIDIA driver. This downloads PyTorch CUDA 12.8 wheels and optional image dependencies.
if not exist .venv\Scripts\python.exe goto missing_venv
.venv\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu128 || goto fail
.venv\Scripts\python.exe -m pip install -r requirements-images.txt || goto fail
.venv\Scripts\python.exe -c "import torch; assert torch.cuda.is_available(), 'CUDA not available'; print(torch.cuda.get_device_name(0))" || goto fail
echo Read the model license before enabling. Start with start_with_images.bat.
if not defined NEXORA_UNATTENDED pause
exit /b 0
:missing_venv
echo Run install.bat first.
goto fail
:fail
echo Optional image installation failed.
if not defined NEXORA_UNATTENDED pause
exit /b 1
