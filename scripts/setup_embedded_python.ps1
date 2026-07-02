#Requires -Version 5.1
<#
.SYNOPSIS
  Download and configure an embedded Python runtime for QuanTray Windows bundles.
#>
param(
    [string]$PythonVersion = "3.12.7",
    [string]$RuntimeDir = ""
)

$ErrorActionPreference = "Stop"

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptRoot
if (-not $RuntimeDir) {
    $RuntimeDir = Join-Path $ProjectRoot "python-backend\runtime"
}

$MajorMinor = ($PythonVersion -split '\.')[0..1] -join '.'
$EmbedZip = "python-$PythonVersion-embed-amd64.zip"
$EmbedUrl = "https://www.python.org/ftp/python/$PythonVersion/$EmbedZip"
$TempDir = Join-Path $env:TEMP "quantray-python-setup"
$ZipPath = Join-Path $TempDir $EmbedZip
$GetPipUrl = "https://bootstrap.pypa.io/get-pip.py"
$GetPipPath = Join-Path $TempDir "get-pip.py"
$Requirements = Join-Path $ProjectRoot "python-backend\requirements.txt"

Write-Host "QuanTray embedded Python setup"
Write-Host "  Version : $PythonVersion"
Write-Host "  Runtime : $RuntimeDir"

New-Item -ItemType Directory -Force -Path $TempDir | Out-Null
if (Test-Path $RuntimeDir) {
    Remove-Item -Recurse -Force $RuntimeDir
}
New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null

Write-Host "Downloading embeddable Python..."
Invoke-WebRequest -Uri $EmbedUrl -OutFile $ZipPath -UseBasicParsing
Expand-Archive -Path $ZipPath -DestinationPath $RuntimeDir -Force

$PthFile = Join-Path $RuntimeDir "python$($MajorMinor -replace '\.', '')_pth"
if (-not (Test-Path $PthFile)) {
    throw "Expected path file not found: $PthFile"
}

Write-Host "Enabling site-packages in $PthFile"
$pthContent = Get-Content $PthFile -Raw
$pthContent = $pthContent -replace '#import site', 'import site'
if ($pthContent -notmatch '(?m)^Lib\\site-packages') {
    $pthContent += "`nLib\site-packages`n"
}
Set-Content -Path $PthFile -Value $pthContent -NoNewline

Write-Host "Bootstrapping pip..."
Invoke-WebRequest -Uri $GetPipUrl -OutFile $GetPipPath -UseBasicParsing
$PythonExe = Join-Path $RuntimeDir "python.exe"
& $PythonExe $GetPipPath --no-warn-script-location

Write-Host "Installing requirements into embedded runtime..."
& $PythonExe -m pip install --no-warn-script-location -r $Requirements --target (Join-Path $RuntimeDir "Lib\site-packages")

Write-Host "Embedded Python ready at $RuntimeDir"
