# EnterpriseIQ - start the full native stack (Postgres, Elasticsearch, backend, frontend).
# Ollama is assumed to already be running as its own background service.
# Usage: powershell -ExecutionPolicy Bypass -File .\start-native.ps1

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

# --- Load .env into this process's environment ---
Get-Content (Join-Path $root '.env') | ForEach-Object {
    if ($_ -match '^\s*#' -or $_ -notmatch '=') { return }
    $name, $value = $_ -split '=', 2
    [System.Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim())
}

function Stop-Port($port, $label) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if (-not $conns) { return }
    $conns | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object {
        Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue
        Write-Host "  Stopped stale $label (port $port, pid $_)." -ForegroundColor Yellow
    }
    Start-Sleep -Seconds 1
}

function Wait-Http($url, $label, $timeoutSec = 90) {
    $deadline = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest -Uri $url -TimeoutSec 3 -UseBasicParsing | Out-Null
            Write-Host "  $label is up." -ForegroundColor Green
            return
        } catch { Start-Sleep -Seconds 2 }
    }
    Write-Warning "  $label did not respond within $timeoutSec s - check its window for errors."
}

# --- 1. Postgres ---
Write-Host "Starting Postgres..." -ForegroundColor Cyan
& "$env:PG_BIN\pg_ctl.exe" -D "$env:PG_DATA" -l "$root\..\pg.log" -o "-p $env:PG_PORT" start
Start-Sleep -Seconds 2

# --- 2. Elasticsearch ---
Write-Host "Starting Elasticsearch..." -ForegroundColor Cyan
Stop-Port 9200 "Elasticsearch"
Start-Process -WindowStyle Minimized -FilePath "$env:ES_HOME\bin\elasticsearch.bat"
Wait-Http "http://localhost:9200/_cluster/health" "Elasticsearch" 120

# --- 3. Backend ---
Write-Host "Starting backend on port $env:BACKEND_PORT..." -ForegroundColor Cyan
Stop-Port $env:BACKEND_PORT "Backend"
Start-Process -WindowStyle Minimized -WorkingDirectory "$root\backend" -FilePath "$root\backend\venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "$env:BACKEND_PORT"
Wait-Http "http://localhost:$env:BACKEND_PORT/health" "Backend"

# --- 4. Frontend ---
Write-Host "Starting frontend on port $env:FRONTEND_PORT..." -ForegroundColor Cyan
Stop-Port $env:FRONTEND_PORT "Frontend"
Start-Process -WindowStyle Minimized -WorkingDirectory "$root\frontend" -FilePath "cmd.exe" `
    -ArgumentList "/c", "npx vite --port $env:FRONTEND_PORT --host"
Wait-Http "http://localhost:$env:FRONTEND_PORT" "Frontend"

Write-Host ""
Write-Host "=== EnterpriseIQ is running ===" -ForegroundColor Green
Write-Host "  App:      http://localhost:$env:FRONTEND_PORT"
Write-Host "  API docs: http://localhost:$env:BACKEND_PORT/docs"
Write-Host "  Login:    admin@demo.com / demo123"
