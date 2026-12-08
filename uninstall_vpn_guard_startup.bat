@echo off
setlocal
set "STARTUP_VBS=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\CapCutProtonVPNGuard.vbs"
if exist "%STARTUP_VBS%" del /F /Q "%STARTUP_VBS%"
powershell -NoProfile -Command "$target = '%~dp0capcut_vpn_guard.py'.ToLower(); Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe' or Name='python.exe'\" | Where-Object { $_.CommandLine -and $_.CommandLine.ToLower().Contains($target) } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Could not terminate one or more watcher processes cleanly.
) else (
    echo Removed CapCutProtonVPNGuard from Windows Startup and stopped watcher.
)
pause
