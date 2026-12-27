@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -X utf8 launcher.py %*
if errorlevel 1 pause
endlocal
