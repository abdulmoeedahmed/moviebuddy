@echo off
rem Bring the Neon database up to the current line-up: posters (004) and the week of 10 Nov 2026 (005).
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
"C:\Program Files\PostgreSQL\18\bin\psql.exe" "!NEON_URL!" -v ON_ERROR_STOP=1 -f migrations\004_posters.sql -f migrations\005_lineup_nov_2026.sql
pause
