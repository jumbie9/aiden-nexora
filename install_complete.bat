@echo off
setlocal
cd /d "%~dp0"
echo === Aiden Aether 2.7 - The Machine ===
echo Prerequisites: Python 3.12 x64, Ollama running, current NVIDIA driver.
echo This downloads packages and model weights. Internet required.
set NEXORA_UNATTENDED=1
call install.bat
if errorlevel 1 goto fail
call install_images.bat
if errorlevel 1 goto fail
echo.
echo Core and image dependencies installed. Start with start_machine.bat.
echo Image model weights download in Image Studio. Docker is optional and installed separately.
pause
exit /b 0
:fail
echo Installation stopped. Read the first error above and consult the setup guide.
pause
exit /b 1
