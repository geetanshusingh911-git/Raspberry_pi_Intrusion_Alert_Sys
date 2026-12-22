@echo off
setlocal
cd /d "%~dp0laptop"
if not exist ".venv\Scripts\python.exe" (
 python -m venv .venv || goto failed
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --no-index --find-links wheels gpiozero opencv-python || "%PY%" -m pip install gpiozero opencv-python || goto failed
"%PY%" dashboard.py
if errorlevel 1 goto failed
exit /b
:failed
echo Use Windows x64 Python 3.12 with Tk and pip. Extract all files first.
pause
