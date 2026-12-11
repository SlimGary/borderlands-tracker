@echo off
rem Web dashboard only (no window): open the URL on a phone, tablet or a second monitor.
rem   serve.bat          = port 8788, reachable from your LAN
rem   serve.bat 8790     = another port
setlocal
cd /d "%~dp0"
call :findpy || exit /b 1
set "PORT=%~1"
if "%PORT%"=="" set "PORT=8788"
echo dashboard: http://127.0.0.1:%PORT%/   (close this window or press Ctrl+C to stop)
%PY% bl2_live.py --serve %PORT% --lan
if errorlevel 1 pause
exit /b

:findpy
rem Python 3: the "py" launcher first, then python on the PATH.
set "PY="
set "PYW="
where py >nul 2>nul && set "PY=py -3"
where pyw >nul 2>nul && set "PYW=pyw -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PYW where pythonw >nul 2>nul && set "PYW=pythonw"
if not defined PYW set "PYW=%PY%"
if defined PY exit /b 0
echo Python 3 is needed: https://www.python.org/downloads/
echo (in the installer, tick "Add python.exe to PATH")
pause
exit /b 1
