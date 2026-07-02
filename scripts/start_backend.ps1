#Requires -Version 5.1
param(
    [string]$ApiHost = "127.0.0.1",
    [int]$Port = 8765,
    [string]$DataDir = ""
)

$ErrorActionPreference = "Stop"

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptRoot
$BackendDir = Join-Path $ProjectRoot "python-backend"
$EmbeddedPython = Join-Path $BackendDir "runtime\python.exe"

if (-not $DataDir) {
    $DataDir = Join-Path $ProjectRoot "data\storage"
}

$env:QUANTRAY_API_HOST = $ApiHost
$env:QUANTRAY_API_PORT = "$Port"
$env:QUANTRAY_DATA_DIR = $DataDir

if (Test-Path $EmbeddedPython) {
    Write-Host "Starting backend with embedded Python: $EmbeddedPython"
    $Python = $EmbeddedPython
} else {
    Write-Host "Embedded runtime not found; falling back to system Python"
    $Python = "python"
}

Push-Location $BackendDir
try {
    & $Python -m quantray
} finally {
    Pop-Location
}
