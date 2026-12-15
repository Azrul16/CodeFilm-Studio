@echo off
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Install Node.js 22 or newer, then run this file again.
  pause
  exit /b 1
)
call npm.cmd ci
if errorlevel 1 (
  pause
  exit /b 1
)
node src/cli.mjs doctor
call SetupSpeech.cmd
pause
