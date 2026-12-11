@echo off
rem Scrolling log of challenge changes while you play.
rem   watch.bat        = poll every 15s
rem   watch.bat 5      = poll every 5s
setlocal
cd /d "%~dp0"
call :findpy || exit /b 1
set "EVERY=%~1"
if "%EVERY%"=="" set "EVERY=15"
%PY% bl2_ca.py --watch %EVERY%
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
