<#
AegisScan dev runner — start the whole stack (backend + frontend) automatically.

  .\run.ps1 help             Show this usage
  .\run.ps1 setup            Create .env, venv, install backend + frontend deps
  .\run.ps1 db               Start Postgres via Docker (docker compose up -d db)
  .\run.ps1 backend          Run the FastAPI backend on http://localhost:8000
  .\run.ps1 backend -UsePostgres   Force Postgres mode instead of SQLite fallback
  .\run.ps1 frontend         Run the Next.js frontend on http://localhost:3000
  .\run.ps1 all              Run backend + frontend in separate windows
  .\run.ps1 stop             Stop backend/frontend listeners (ports 8000, 3000)
  .\run.ps1 migrate          Run alembic upgrade head (Postgres mode only)
  .\run.ps1 test             Run the backend pytest suite
  .\run.ps1 lint             Run ruff (backend) + eslint (frontend)

Backend DB auto-detection:
  - If DATABASE_URL is already set in the environment, it is used as-is.
  - Else if `-UsePostgres` is passed OR a connection with the configured
    Postgres credentials succeeds on localhost:5432, the backend connects to
    Postgres (alembic migrations are applied first).
  - Else it falls back to a local SQLite file (backend/aegisscan_dev.db) with
    `python -m app.core.init_db`, so the stack runs without Docker at all.
#>

[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [string]$Command = "help",
  [switch]$UsePostgres
)

$ErrorActionPreference = "Stop"

$Root     = $PSScriptRoot
$Backend  = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Python   = Join-Path $Root ".venv\Scripts\python.exe"
$EnvFile  = Join-Path $Root ".env"
$DevDb    = (Join-Path $Backend "aegisscan_dev.db") -replace "\\", "/"
$SqliteUrl = "sqlite+aiosqlite:///$DevDb"

function Write-Step([string]$msg) { Write-Host "==> $msg" -ForegroundColor Cyan }

function Get-EnvValue([string]$Name, [string]$Default = "") {
  if (Test-Path $EnvFile) {
    $line = Get-Content $EnvFile | Where-Object { $_ -match "^$Name=" } | Select-Object -First 1
    if ($line) { return ($line -replace "^$Name=", "").Trim().Trim('"') }
  }
  return $Default
}

function Ensure-Env {
  if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $Root ".env.example") $EnvFile
    Write-Step "created .env from .env.example"
  }
}

function Ensure-Venv {
  if (-not (Test-Path $Python)) {
    Write-Step "creating Python venv"
    python -m venv (Join-Path $Root ".venv")
  }
}

function Ensure-BackendDeps {
  Push-Location $Backend
  try {
    # Skip reinstall when already installed - `setup` installs once, and every
    # other command would otherwise rebuild the editable wheel each time.
    & $Python -m pip show aegisscan-api 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { return }
    & $Python -m pip install -e ".[dev]"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed (exit $LASTEXITCODE)." }
  } finally { Pop-Location }
}

function Ensure-FrontendDeps {
  if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
    Push-Location $Frontend
    try { & npm.cmd install } finally { Pop-Location }
  }
}

function Test-TcpPort([int]$Port) {
  $client = New-Object System.Net.Sockets.TcpClient
  try {
    $iar = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
    if (-not $iar.AsyncWaitHandle.WaitOne(1000)) { return $false }
    $client.EndConnect($iar)
    return $true
  } catch { return $false }
  finally { $client.Close() }
}

function Test-PostgresReady {
  # Try a real connection with the resolved credentials (a listening port alone
  # is not enough - a stray local Postgres without the aegisscan role fails).
  Set-PostgresEnv
  $probeFile = Join-Path $env:TEMP "aegisscan_pgprobe.py"
  @'
import asyncio, asyncpg, os, sys
async def go():
    try:
        conn = await asyncpg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=int(os.environ["POSTGRES_PORT"]),
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            database=os.environ["POSTGRES_DB"],
            timeout=4,
        )
        await conn.close()
        return True
    except Exception:
        return False
sys.exit(0 if asyncio.run(go()) else 1)
'@ | Set-Content -LiteralPath $probeFile -Encoding UTF8
  & $Python $probeFile | Out-Null
  return $LASTEXITCODE -eq 0
}

function Set-PostgresEnv {
  $env:POSTGRES_HOST     = "localhost"
  $env:POSTGRES_PORT     = Get-EnvValue "POSTGRES_PORT" "5432"
  $env:POSTGRES_USER     = Get-EnvValue "POSTGRES_USER" "aegisscan"
  $env:POSTGRES_PASSWORD = Get-EnvValue "POSTGRES_PASSWORD" "aegisscan"
  $env:POSTGRES_DB       = Get-EnvValue "POSTGRES_DB" "aegisscan"
}

function Start-Backend {
  Ensure-Venv
  Ensure-BackendDeps

  # Respect an explicitly provided DATABASE_URL, otherwise auto-detect.
  $explicit = $env:DATABASE_URL
  Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue

  Push-Location $Backend
  try {
    if ($explicit) {
      $env:DATABASE_URL = $explicit
      Write-Step "backend db: using DATABASE_URL=$explicit"
    }
    elseif ($UsePostgres -or (Test-PostgresReady)) {
      Set-PostgresEnv
      Write-Step "backend db: Postgres ready (running alembic migrations)"
      & $Python -m alembic upgrade head
      if ($LASTEXITCODE -ne 0) { throw "alembic upgrade failed (exit $LASTEXITCODE). Check Postgres credentials in .env." }
    }
    else {
      $env:DATABASE_URL = $SqliteUrl
      Write-Step "backend db: no usable Postgres found -> SQLite fallback ($DevDb)"
      & $Python -m app.core.init_db
      if ($LASTEXITCODE -ne 0) { throw "init_db failed (exit $LASTEXITCODE)." }
    }
    Write-Step "backend: http://localhost:8000  (docs at /docs)"
    & $Python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
  } finally { Pop-Location }
}

function Start-Frontend {
  if (-not (Test-Path (Join-Path $Frontend "package.json"))) {
    Write-Host "frontend/ does not look like a Next.js project. Skipping." -ForegroundColor Yellow
    return
  }
  Ensure-FrontendDeps
  Push-Location $Frontend
  try {
    Write-Step "frontend: http://localhost:3000"
    & npm.cmd run dev
  } finally { Pop-Location }
}

function Stop-ProcessTree([int]$ProcessId) {
  # uvicorn --reload keeps a parent reloader that respawns the child, so killing
  # just the port owner is not enough - kill the whole parent/child chain.
  foreach ($child in Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object { $_.ParentProcessId -eq $ProcessId }) {
    Stop-ProcessTree ([int]$child.ProcessId)
  }
  Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue
}

switch ($Command) {
  "setup" {
    Ensure-Env
    Ensure-Venv
    & $Python -m pip install -e ".[dev]"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed (exit $LASTEXITCODE)." }
    Ensure-FrontendDeps
    Write-Step "setup complete. Run .\run.ps1 all"
  }
  "db" {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
      Write-Host "Docker is not installed. Install Docker Desktop, or just use .\run.ps1 backend (SQLite fallback)." -ForegroundColor Yellow
      exit 1
    }
    Push-Location $Root
    try { docker compose up -d db } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw "docker compose failed (exit $LASTEXITCODE)." }
  }
  "backend" { Start-Backend }
  "frontend" { Start-Frontend }
  "all" {
    # Never install in the foreground: the spawned windows self-provision
    # (Ensure-Venv / Ensure-BackendDeps / Ensure-FrontendDeps, all skippable).
    # `setup` is the place to do a one-time install.
    Ensure-Env
    $ps = Join-Path $Root "run.ps1"
    Start-Process powershell -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", $ps, "backend")
    Start-Process powershell -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", $ps, "frontend")
    Write-Host ""
    Write-Host "AegisScan started in two windows:" -ForegroundColor Green
    Write-Host "  Backend  -> http://localhost:8000  (API docs: /docs)"
    Write-Host "  Frontend -> http://localhost:3000"
    Write-Host "Stop them with .\run.ps1 stop" -ForegroundColor Yellow
  }
  "stop" {
    $targets = @()
    foreach ($port in 8000, 3000) {
      Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { $targets += $_.OwningProcess }
    }
    $targets | Select-Object -Unique | ForEach-Object { Stop-ProcessTree $_ }
    Write-Step "stopped listeners on ports 8000 and 3000"
  }
  "migrate" {
    Ensure-Venv
    Set-PostgresEnv
    Push-Location $Backend
    try {
      & $Python -m alembic upgrade head
      if ($LASTEXITCODE -ne 0) { throw "alembic upgrade failed (exit $LASTEXITCODE)." }
    } finally { Pop-Location }
  }
  "test" {
    Ensure-Venv
    Push-Location $Backend
    try {
      & $Python -m pytest -q
      if ($LASTEXITCODE -ne 0) { exit 1 }
    } finally { Pop-Location }
  }
  "lint" {
    Ensure-Venv
    Push-Location $Backend
    try {
      & $Python -m ruff check app tests
      if ($LASTEXITCODE -ne 0) { exit 1 }
    } finally { Pop-Location }
    Push-Location $Frontend
    try {
      & npm.cmd run lint
      if ($LASTEXITCODE -ne 0) { exit 1 }
    } finally { Pop-Location }
  }
  default {
    Write-Host @"
AegisScan dev runner - start the whole stack automatically.

  .\run.ps1 setup            Create .env, venv, install backend + frontend deps
  .\run.ps1 db               Start Postgres via Docker (docker compose up -d db)
  .\run.ps1 backend          Run the FastAPI backend on http://localhost:8000
  .\run.ps1 backend -UsePostgres   Force Postgres mode instead of SQLite fallback
  .\run.ps1 frontend         Run the Next.js frontend on http://localhost:3000
  .\run.ps1 all              Run backend + frontend in separate windows
  .\run.ps1 stop             Stop backend/frontend listeners (ports 8000, 3000)
  .\run.ps1 migrate          Run alembic upgrade head (Postgres mode only)
  .\run.ps1 test             Run the backend pytest suite
  .\run.ps1 lint             Run ruff (backend) + eslint (frontend)
"@ -ForegroundColor Cyan
  }
}
