@echo off
rem Fill a spare monitor with the tracker (default: monitor 2), big and opaque.
rem   screen.bat        = monitor 2
rem   screen.bat 3      = monitor 3
rem   monitor.bat       = list your screens if you are not sure
rem Also serves the web dashboard on http://127.0.0.1:8788/
setlocal
cd /d "%~dp0"
call :findpy || exit /b 1
set "MON=%~1"
if "%MON%"=="" set "MON=2"
start "BL2 tracker" %PYW% bl2_live.py --overlay --big --alpha 1.0 --monitor %MON% --serve 8788
echo tracker filling monitor %MON%
echo dashboard: http://127.0.0.1:8788/
echo wrong screen? monitor.bat  then  screen.bat 3     errors: bl2_live_error.log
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
