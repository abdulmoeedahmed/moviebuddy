@echo off
rem ===========================================================================
rem  Set up the MovieBuddy database on Neon (or any hosted PostgreSQL).
rem  Double-click, paste the connection string, follow the prompts.
rem
rem  WARNING: this creates the tables from scratch - any existing MovieBuddy
rem  data in that database is deleted. Run it once, when first deploying.
rem ===========================================================================
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PSQL=C:\Program Files\PostgreSQL\18\bin\psql.exe"
set PGCLIENTENCODING=UTF8

echo.
echo  Paste your Neon connection string (it starts with postgresql://)
echo  then press Enter. Right-click pastes in this window.
echo.
set /p "NEON_URL=Connection string: "
if "!NEON_URL!"=="" (
  echo No connection string given.
  pause
  exit /b 1
)

echo.
echo  [1/2] Creating tables and loading Karachi data...
"%PSQL%" "!NEON_URL!" -v ON_ERROR_STOP=1 -q -f schema.sql -f seed.sql -f constraint_tests.sql
if errorlevel 1 (
  echo.
  echo  Something went wrong - see the message above. Nothing else was changed.
  pause
  exit /b 1
)

echo.
echo  [2/2] Create your admin account for the website.
set /p "ADMIN_EMAIL=Admin e-mail: "
cd /d "%~dp0..\backend"
set "DATABASE_URL=!NEON_URL!"
.venv\Scripts\python.exe -m app.scripts.create_admin --email "!ADMIN_EMAIL!" --name "MovieBuddy Admin" --show

echo.
echo  Done. The cloud database is ready.
pause
