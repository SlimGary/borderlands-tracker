@echo off
rem Small floating always-on-top panel (for the screen you play on).
setlocal
cd /d "%~dp0"
call :findpy || exit /b 1
start "BL2 tracker" %PYW% bl2_live.py --overlay --alpha 0.86 %*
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
