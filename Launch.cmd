@echo off
cd /d "%~dp0"
if exist "CodeFilm Studio.exe" (
  "CodeFilm Studio.exe"
  exit /b
)
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3 with Tkinter is required for the desktop interface.
  echo Install Python, or use the Node.js command-line interface described in README.md.
  pause
  exit /b 1
)
python app.py
if errorlevel 1 pause
