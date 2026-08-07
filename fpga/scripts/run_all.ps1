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
if (-not $env:RADAR_REPORT_DIR) {
    $env:RADAR_REPORT_DIR = Join-Path $env:RADAR_BUILD_DIR "reports"
}
$env:RADAR_EVENT_FILE = Join-Path $env:RADAR_REPORT_DIR "vivado_fullpath_events.csv"

function Invoke-VivadoScript([string]$Script) {
    & vivado -mode batch -source $Script
    if ($LASTEXITCODE -ne 0) {
        throw "Vivado failed while running $Script (exit $LASTEXITCODE)."
    }
}

function Invoke-Python([string[]]$Arguments) {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        & python @Arguments
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 @Arguments
    } else {
        throw "Python 3 is required for the reference checks."
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Python reference check failed (exit $LASTEXITCODE): $Arguments"
    }
}

Invoke-Python @(
    "algorithm/scripts/pack_hardware_parameters.py"
)
Invoke-Python @(
    "algorithm/scripts/voting_reference.py",
    "--output", "examples/voting/voting_vectors.txt",
    "--seed", "260807", "--random-cycles", "4096"
)
Invoke-Python @(
    "algorithm/evaluation/verify_frozen_metrics.py"
)
Invoke-Python @(
    "reports/manuscript_basis/build_numeric_ledger.py"
)

Invoke-VivadoScript "fpga/scripts/create_project.tcl"
Invoke-VivadoScript "fpga/scripts/run_voter_simulation.tcl"
Invoke-VivadoScript "fpga/scripts/run_vivado_simulation.tcl"
Invoke-Python @(
    "algorithm/scripts/verify_fullpath_reference.py",
    "--events", $env:RADAR_EVENT_FILE
)
Invoke-VivadoScript "fpga/scripts/run_implementation.tcl"
$env:RADAR_DCP_PATH = Join-Path $env:RADAR_REPORT_DIR "CNN_top_postroute_physopt.dcp"
Invoke-VivadoScript "fpga/scripts/audit_voter_netlist.tcl"

Write-Host "RELEASE_GATE_PASS voting, full-path, implementation, and routed-netlist audit"
