$ErrorActionPreference='Stop'
. "$PSScriptRoot/scripts/environment.ps1"
& .venv/Scripts/python.exe scripts/lifecycle.py stop
if($LASTEXITCODE -ne 0){throw 'Shutdown failed; inspect logs.'}
