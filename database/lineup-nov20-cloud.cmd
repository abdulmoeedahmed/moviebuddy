@echo off
rem Line-up 20-26 Nov 2026 (migration 013): new films and a week of showtimes from the cinemas' websites.
rem Uses DATABASE_URL_UNPOOLED from ..\.env.local, or asks for a connection string.
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set PGCLIENTENCODING=UTF8
set "NEON_URL="
if exist "..\.env.local" (
  for /f "usebackq tokens=1,* delims==" %%a in ("..\.env.local") do (
    if "%%a"=="DATABASE_URL_UNPOOLED" set "NEON_URL=%%b"
  )
)
if defined NEON_URL (
  set "NEON_URL=!NEON_URL:"=!"
) else (
  set /p "NEON_URL=Paste your Neon connection string and press Enter: "
)
"C:\Program Files\PostgreSQL\18\bin\psql.exe" "!NEON_URL!" -v ON_ERROR_STOP=1 -f migrations\013_lineup_nov_20_2026.sql
pause
