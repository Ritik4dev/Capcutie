@echo off
setlocal enabledelayedexpansion
set "STARTUP_VBS=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\CapCutProtonVPNGuard.vbs"
set "PYW=%~dp0.venv\Scripts\pythonw.exe"
set "SCRIPT=%~dp0capcut_vpn_guard.py"

if not exist "!PYW!" (
  echo [ERROR] Virtual environment not found: "!PYW!"
  pause
  exit /b 1
)
if not exist "!SCRIPT!" (
  echo [ERROR] Script not found: "!SCRIPT!"
  pause
  exit /b 1
)

> "!STARTUP_VBS!" echo Set WshShell = CreateObject^("WScript.Shell"^)
>> "!STARTUP_VBS!" echo WshShell.CurrentDirectory = "%~dp0"
>> "!STARTUP_VBS!" echo WshShell.Run """!PYW!"" ""!SCRIPT!""", 0, False

echo Installed background auto-watcher into Windows Startup:
echo   !STARTUP_VBS!
echo Starting CapCut Proton VPN guard now...
start "" "!PYW!" "!SCRIPT!"
pause
