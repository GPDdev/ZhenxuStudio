@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (py -3.13 -m venv .venv || goto failed)
.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -r requirements.txt || goto failed
.venv\Scripts\python.exe install_runtime.py || goto failed
echo Installation complete.
pause
exit /b 0
:failed
echo Installation failed. See README.md.
pause
exit /b 1
