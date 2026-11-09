@echo off
rem ===========================================================================
rem  MovieBuddy launcher - double-click to start the API and the website.
rem  Opens two windows; close them (or press Ctrl+C in each) to stop.
rem
rem  Other devices on the same Wi-Fi/network open:  http://<this PC's IP>:5173
rem  (the IP is printed below). PostgreSQL must be running (it starts with Windows).
rem ===========================================================================
cd /d "%~dp0"

start "MovieBuddy API (port 8000)" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
start "MovieBuddy Website (port 5173)" cmd /k "cd /d "%~dp0frontend" && "C:\Program Files\nodejs\npm.cmd" run dev"

echo.
echo  MovieBuddy is starting in two new windows.
echo.
echo  On this PC:            http://localhost:5173
echo  On phones / laptops on the same network:
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254*' }).IPAddress"`) do echo                          http://%%i:5173
echo.
pause
