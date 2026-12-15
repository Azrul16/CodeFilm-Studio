@echo off
cd /d "%~dp0"
if not exist "tools\runtime\Scripts\python.exe" call SetupSpeech.cmd
"tools\runtime\Scripts\python.exe" -m pip install pyinstaller==6.22.0
if errorlevel 1 exit /b 1
"tools\runtime\Scripts\python.exe" -m PyInstaller --noconfirm --onefile --console --name "CodeFilm Studio" --distpath . --workpath tools\build --specpath tools --exclude-module faster_whisper --exclude-module sherpa_onnx --exclude-module onnxruntime --exclude-module torch --exclude-module numpy --exclude-module PIL app.py
if errorlevel 1 exit /b 1
echo Built CodeFilm Studio.exe. Keep it beside the application folders.
pause
