@echo off
setlocal
cd /d "%~dp0"
set NEXORA_WEB=0
set NEXORA_IMAGE_OFFLINE=1
call "%~dp0start_machine.bat"
endlocal
