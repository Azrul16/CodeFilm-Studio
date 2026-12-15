param([switch]$NoBrowser)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/scripts/environment.ps1"
if(!(Test-Path '.venv/Scripts/python.exe')){throw 'Run setup.bat first.'}
New-Item -ItemType Directory -Force logs,data | Out-Null
if(!(Test-Path 'CodeFilm Studio.exe')){throw 'Build CodeFilm Studio.exe with BuildEXE.cmd first.'}
if($NoBrowser){& '.\CodeFilm Studio.exe' --no-browser}else{& '.\CodeFilm Studio.exe'}
exit $LASTEXITCODE
