$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $RepoRoot

if (-not (Get-Command vivado -ErrorAction SilentlyContinue)) {
    throw "Vivado is not available on PATH. Use Vivado 2025.1 build 6140274."
}

if (-not $env:RADAR_BUILD_DIR) {
    $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $env:RADAR_BUILD_DIR = Join-Path $RepoRoot "build\vivado-$Stamp"
}

function Invoke-VivadoScript([string]$Script) {
    & vivado -mode batch -source $Script
    if ($LASTEXITCODE -ne 0) {
        throw "Vivado failed while running $Script (exit $LASTEXITCODE)."
    }
}

Invoke-VivadoScript "fpga/scripts/create_project.tcl"
Invoke-VivadoScript "fpga/scripts/run_vivado_simulation.tcl"
Invoke-VivadoScript "fpga/scripts/run_implementation.tcl"

Write-Host "Vivado accelerator-core simulation and internal implementation gates passed."
