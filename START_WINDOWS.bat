@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 --version >nul 2>&1
if not errorlevel 1 goto py312
py -3.11 --version >nul 2>&1
if not errorlevel 1 goto py311
:fallback
python --version >nul 2>&1
if not errorlevel 1 goto python
echo Install Python 3.12 64-bit from https://www.python.org/downloads/windows/ and retry.
pause
exit /b 1
:py312
py -3.12 bootstrap.py %*
goto finish
:py311
py -3.11 bootstrap.py %*
goto finish
:python
python bootstrap.py %*
:finish
set "rc=%errorlevel%"
pause
exit /b %rc%
