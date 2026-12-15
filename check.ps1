. "$PSScriptRoot/scripts/environment.ps1"
& .venv/Scripts/python.exe scripts/diagnostics.py
exit $LASTEXITCODE
