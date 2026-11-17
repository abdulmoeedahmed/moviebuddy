@echo off
rem E-ticket door check (migration 010): adds checked_in_at / checked_in_by to bookings.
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
"C:\Program Files\PostgreSQL\18\bin\psql.exe" "!NEON_URL!" -v ON_ERROR_STOP=1 -f migrations\010_ticket_checkin.sql
pause
