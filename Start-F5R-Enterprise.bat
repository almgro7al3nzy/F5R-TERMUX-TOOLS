@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_desktop.ps1"
if errorlevel 1 (
  echo F5R could not start. Check logs\error.log and logs\desktop.stderr.log.
  pause
)
