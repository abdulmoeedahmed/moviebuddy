<#
  MovieBuddy - one-command setup for a new Windows machine (e.g. the laptop).

  Before running:
    1. Install Git (https://git-scm.com) and PostgreSQL 18
       (https://www.postgresql.org/download/windows/) - remember the "postgres" password.
    2. Clone the project:
         git clone https://github.com/abdulmoeedahmed/moviebuddy.git $HOME\Desktop\MovieBuddy

  Then, in PowerShell:
    cd $HOME\Desktop\MovieBuddy
    powershell -ExecutionPolicy Bypass -File .\setup-laptop.ps1

  What it does (safe to run again - it never overwrites an existing database or .env):
    - installs Python 3.13 and Node.js LTS with winget if they are missing
    - creates the local databases moviebuddy (+ all data) and moviebuddy_test
    - writes backend\.env (local database, new random JWT key)
    - creates backend\.venv and installs the Python packages
    - installs the website packages (npm install)

  -ResetDatabase   recreate the local moviebuddy database from scratch (deletes local data)
#>
param([switch]$ResetDatabase)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root

function Step($text) { Write-Host ''; Write-Host ">> $text" -ForegroundColor Cyan }
function Ok($text)   { Write-Host "   $text" -ForegroundColor Green }
function Note($text) { Write-Host "   $text" -ForegroundColor Yellow }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Have($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Winget-Install($id, $name) {
    if (-not (Have 'winget')) { throw "$name is missing and winget is not available. Install $name manually, then run this again." }
    Note "Installing $name (Windows may ask for permission)..."
    winget install --id $id --exact --silent --accept-package-agreements --accept-source-agreements
    Refresh-Path
}

# ----------------------------------------------------------------- tools --
Step 'Checking tools'
if (-not (Have 'git')) { throw 'Git is not installed. Install it from https://git-scm.com, then run this again.' }
Ok 'Git found'

$python = $null
foreach ($c in @('py -3.13', 'python')) {
    try {
        $v = & cmd /c "$c --version 2>&1"
        if ($v -match 'Python 3\.(1[2-9])') { $python = $c; break }
    } catch { }
}
if (-not $python) {
    Winget-Install 'Python.Python.3.13' 'Python 3.13'
    $python = 'py -3.13'
}
Ok "Python: $(& cmd /c "$python --version 2>&1")"

$npm = 'C:\Program Files\nodejs\npm.cmd'
if (-not (Test-Path $npm)) {
    Winget-Install 'OpenJS.NodeJS.LTS' 'Node.js LTS'
}
if (-not (Test-Path $npm)) { throw 'Node.js did not install to C:\Program Files\nodejs. Install it from https://nodejs.org, then run this again.' }
Ok "Node.js: $(& 'C:\Program Files\nodejs\node.exe' --version)"

$psql = Get-ChildItem 'C:\Program Files\PostgreSQL\*\bin\psql.exe' -ErrorAction SilentlyContinue |
        Sort-Object { [int]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
if (-not $psql) { throw 'PostgreSQL is not installed. Install PostgreSQL 18 from https://www.postgresql.org/download/windows/ , then run this again.' }
$psql = $psql.FullName
Ok "PostgreSQL: $psql"

# ------------------------------------------------------------- database --
Step 'Local database'
$secure = Read-Host 'Enter the password of the "postgres" user (set when you installed PostgreSQL)' -AsSecureString
$pgPassword = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
$env:PGPASSWORD = $pgPassword          # only for this script's process
$env:PGCLIENTENCODING = 'UTF8'

# psql prints notices on stderr; in Windows PowerShell that must not count as a failure,
# so database commands run with errors "continue" and are judged by their exit code.
$ErrorActionPreference = 'Continue'
$null = & $psql -U postgres -h localhost -tAc 'SELECT 1' 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Could not connect to PostgreSQL with that password. Run the script again and check the password.' }

function Db-Exists($name) {
    $r = & $psql -U postgres -h localhost -tAc "SELECT 1 FROM pg_database WHERE datname = '$name'"
    return ($r -match '1')
}

if ((Db-Exists 'moviebuddy') -and -not $ResetDatabase) {
    Ok 'Database "moviebuddy" already exists - left as it is (use -ResetDatabase to rebuild it).'
} else {
    if ($ResetDatabase) {
        Note 'Rebuilding the local "moviebuddy" database...'
        & $psql -U postgres -h localhost -q -c 'DROP DATABASE IF EXISTS moviebuddy' | Out-Null
    }
    Note 'Creating "moviebuddy" with all cinemas, screens, films and shows (takes a minute)...'
    & $psql -U postgres -h localhost -q -v ON_ERROR_STOP=1 -f (Join-Path $root 'database\setup.sql') | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Loading database\setup.sql failed (see the messages above).' }
    Ok 'Database "moviebuddy" ready'
}
if (-not (Db-Exists 'moviebuddy_test')) {
    & $psql -U postgres -h localhost -q -c 'CREATE DATABASE moviebuddy_test' | Out-Null
}
Ok 'Test database "moviebuddy_test" ready'
$ErrorActionPreference = 'Stop'

# ----------------------------------------------------------- backend\.env --
Step 'Settings file backend\.env'
$envFile = Join-Path $root 'backend\.env'
if (Test-Path $envFile) {
    Ok 'backend\.env already exists - left as it is.'
} else {
    $pw = [Uri]::EscapeDataString($pgPassword)
    $bytes = New-Object byte[] 48
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $jwt = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    $lines = @(
        'ENVIRONMENT=development',
        "DATABASE_URL=postgresql+psycopg://postgres:$pw@localhost:5432/moviebuddy",
        "TEST_DATABASE_URL=postgresql+psycopg://postgres:$pw@localhost:5432/moviebuddy_test",
        "JWT_SECRET_KEY=$jwt",
        'ACCESS_TOKEN_EXPIRE_MINUTES=60',
        'CORS_ORIGINS=http://localhost:5173'
    )
    [IO.File]::WriteAllLines($envFile, $lines)     # UTF-8, no BOM
    Ok 'backend\.env written (local database + new secret key)'
}
$pgPassword = $null; $env:PGPASSWORD = $null

# -------------------------------------------------------------- backend --
Step 'Backend (Python packages)'
$venvPy = Join-Path $root 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path $venvPy)) {
    & cmd /c "$python -m venv `"$root\backend\.venv`""
}
& $venvPy -m pip install -q --upgrade pip
& $venvPy -m pip install -q -r (Join-Path $root 'backend\requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Installing the Python packages failed.' }
Ok 'backend\.venv ready'

# ------------------------------------------------------------- frontend --
Step 'Website (npm packages)'
Push-Location (Join-Path $root 'frontend')
& $npm install --no-fund --no-audit
$npmExit = $LASTEXITCODE
Pop-Location
if ($npmExit -ne 0) { throw 'npm install failed.' }
Ok 'frontend\node_modules ready'

# ----------------------------------------------------------------- done --
Step 'Done'
Ok 'Start MovieBuddy:  double-click start-moviebuddy.cmd, then open http://localhost:5173'
Note 'Admin login on this machine: cd backend; .\.venv\Scripts\python.exe -m app.scripts.create_admin --email moviebuddy18@gmail.com'
if (-not (Test-Path (Join-Path $root '.env.local'))) {
    Note 'To update the LIVE Neon database from this machine (the database\*-cloud.cmd scripts),'
    Note 'copy .env.local from the other PC into this folder yourself (USB / your own cloud drive). Never commit it.'
}
Note 'Before working: git pull     When done: commit + git push'
