@echo off
setlocal
cd /d "%~dp0"
set NEXORA_PROVIDER=ollama
set OLLAMA_URL=http://127.0.0.1:11434
set NEXORA_IMAGES=1
set NEXORA_CREATIVE_STUDIO=1
set NEXORA_AUTONOMY=1
call "%~dp0start.bat"
endlocal
