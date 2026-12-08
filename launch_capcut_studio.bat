@echo off
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
set "PYW=%~dp0.venv\Scripts\pythonw.exe"
if not exist "%PYW%" (
    echo [ERROR] .venv\Scripts\pythonw.exe not found in "%~dp0".
    pause
    exit /b 1
)
echo [1/3] Connecting Proton VPN first (waiting up to 35s + 7s settle)...
"%PY%" "%~dp0capcut_vpn_guard.py" --prepare-launch --settle 7
echo [2/3] Starting VPN lifecycle guard and CapCut Desktop...
start "" "%PYW%" "%~dp0capcut_vpn_guard.py"
if exist "%LOCALAPPDATA%\CapCut\Apps\CapCut.exe" (
    tasklist /FI "IMAGENAME eq CapCut.exe" 2>NUL | find /I "CapCut.exe" >NUL
    if errorlevel 1 start "" "%LOCALAPPDATA%\CapCut\Apps\CapCut.exe"
)
echo [3/3] Opening CapCut Studio Dock...
start "" "%PYW%" "%~dp0capcut_studio_dock.py"
