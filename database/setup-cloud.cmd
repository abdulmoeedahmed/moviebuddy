@echo off
rem ===========================================================================
rem  Set up the MovieBuddy database on Neon. Double-click to run.
rem
rem  Uses DATABASE_URL_UNPOOLED from ..\.env.local (written by `neon deploy`).
rem  The direct (unpooled) connection is the right one for creating tables.
rem  If .env.local is missing, it asks you to paste a connection string instead.
rem
rem  WARNING: this creates the tables from scratch - any existing MovieBuddy
rem  data in that database is deleted. Run it once, when first deploying.
rem ===========================================================================
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PSQL=C:\Program Files\PostgreSQL\18\bin\psql.exe"
set PGCLIENTENCODING=UTF8
set "NEON_URL="

if exist "..\.env.local" (
  for /f "usebackq tokens=1,* delims==" %%a in ("..\.env.local") do (
    if "%%a"=="DATABASE_URL_UNPOOLED" set "NEON_URL=%%b"
  )
)
if defined NEON_URL (
  set "NEON_URL=!NEON_URL:"=!"
  echo.
  echo  Using the Neon database from .env.local ^(direct connection^).
) else (
  echo.
  echo  .env.local not found. Paste your Neon connection string and press Enter.
  set /p "NEON_URL=Connection string: "
)
if not defined NEON_URL (
  echo No connection string - nothing done.
  pause
  exit /b 1
)

echo.
echo  This will DELETE any MovieBuddy tables in that database and load fresh data.
set /p "OK=Type YES to continue: "
if /i not "!OK!"=="YES" (
  echo Cancelled - nothing changed.
  pause
  exit /b 0
)

echo.
echo  [1/2] Creating tables and loading Karachi data...
"%PSQL%" "!NEON_URL!" -v ON_ERROR_STOP=1 -q -f schema.sql -f seed.sql -f constraint_tests.sql
if errorlevel 1 (
  echo.
  echo  Something went wrong - see the message above.
  pause
  exit /b 1
)

echo.
echo  [2/2] Create your admin account for the live website.
set /p "ADMIN_EMAIL=Admin e-mail: "
cd /d "%~dp0..\backend"
set "DATABASE_URL=!NEON_URL!"
.venv\Scripts\python.exe -m app.scripts.create_admin --email "!ADMIN_EMAIL!" --name "MovieBuddy Admin" --show

echo.
echo  Done. The cloud database is ready.
pause
