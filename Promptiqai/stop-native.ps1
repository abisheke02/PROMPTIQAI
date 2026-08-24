# EnterpriseIQ - stop the native stack started by start-native.ps1.
# Ollama is left running since it's a shared background service.
# Usage: powershell -ExecutionPolicy Bypass -File .\stop-native.ps1

$root = $PSScriptRoot
Get-Content (Join-Path $root '.env') | ForEach-Object {
    if ($_ -match '^\s*#' -or $_ -notmatch '=') { return }
    $name, $value = $_ -split '=', 2
    [System.Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim())
}

function Stop-Port($port, $label) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if (-not $conns) { Write-Host "  $label (port $port) was not running." -ForegroundColor DarkGray; return }
    $conns | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object {
        Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue
        Write-Host "  Stopped $label (port $port, pid $_)." -ForegroundColor Yellow
    }
}

Write-Host "Stopping EnterpriseIQ native stack..." -ForegroundColor Cyan
Stop-Port $env:FRONTEND_PORT "Frontend"
Stop-Port $env:BACKEND_PORT  "Backend"
Stop-Port 9200               "Elasticsearch"
& "$env:PG_BIN\pg_ctl.exe" -D "$env:PG_DATA" stop -m fast
Write-Host "Done. (Ollama left running - it's shared across projects.)" -ForegroundColor Green
