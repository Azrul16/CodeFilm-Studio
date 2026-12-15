@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
set "PIP_REQUIRE_VIRTUALENV=true"
set "PIP_CACHE_DIR=%CD%\.cache\pip"
".venv\Scripts\python.exe" -m pip install pyinstaller==6.22.0
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --onefile --console --name "CodeFilm Studio" --distpath . --workpath .cache\build --specpath .cache --exclude-module tkinter launcher.py
if errorlevel 1 exit /b 1
echo Built CodeFilm Studio.exe. Keep it beside backend, renderer and .venv.
