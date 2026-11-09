@echo off
rem Roll the cloud database's sample showtimes forward by a week (keeps users and bookings).
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set PGCLIENTENCODING=UTF8
set /p "NEON_URL=Paste your Neon connection string and press Enter: "
"C:\Program Files\PostgreSQL\18\bin\psql.exe" "!NEON_URL!" -v ON_ERROR_STOP=1 -f refresh-shows.sql
pause
