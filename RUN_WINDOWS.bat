@echo off
setlocal
cd /d "%~dp0laptop"
if not exist ".venv\Scripts\python.exe" (
 python -m venv .venv || goto failed
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --disable-pip-version-check --no-index --find-links wheels gpiozero || goto failed
echo 1. Keyboard     2. Automatic demo     3. Webcam
choice /c 123 /n /m "Select 1, 2 or 3: "
if errorlevel 3 goto camera
if errorlevel 2 goto demo
"%PY%" intrusion_system.py keyboard
goto done
:camera
"%PY%" -c "import cv2" 2>nul || "%PY%" -m pip install opencv-python
"%PY%" intrusion_system.py camera
goto done
:demo
"%PY%" intrusion_system.py demo
goto done
:failed
echo Check that Python 3.12 with pip is on PATH and the ZIP is extracted.
:done
pause
