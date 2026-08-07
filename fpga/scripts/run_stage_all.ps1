param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("cdd", "cnn")]
    [string]$Stage
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $RepoRoot

if (-not (Get-Command vivado -ErrorAction SilentlyContinue)) {
    throw "Vivado is not available on PATH. Use Vivado 2025.1 build 6140274."
}

$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
if (-not $env:RADAR_BUILD_DIR) {
    $env:RADAR_BUILD_DIR = Join-Path $RepoRoot "build\vivado-$Stage-$Stamp"
}
if (-not $env:RADAR_REPORT_DIR) {
    $env:RADAR_REPORT_DIR = Join-Path $env:RADAR_BUILD_DIR "reports"
}
$env:RADAR_STAGE = $Stage
$env:RADAR_EVENT_FILE = Join-Path $env:RADAR_REPORT_DIR "${Stage}_only_events.csv"

function Invoke-VivadoScript([string]$Script) {
    & vivado -mode batch -source $Script
    if ($LASTEXITCODE -ne 0) {
        throw "Vivado failed while running $Script (exit $LASTEXITCODE)."
    }
}

Invoke-VivadoScript "fpga/scripts/create_stage_project.tcl"
Invoke-VivadoScript "fpga/scripts/run_stage_simulation.tcl"
Invoke-VivadoScript "fpga/scripts/run_stage_implementation.tcl"

Write-Host "STAGE_RELEASE_GATE_PASS stage=$Stage reports=$env:RADAR_REPORT_DIR"
