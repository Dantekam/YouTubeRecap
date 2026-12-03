@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name YouTubeRecap launcher.py
if errorlevel 1 goto fail
echo Built dist\YouTubeRecap.exe
pause
exit /b 0
:fail
pause
exit /b 1
