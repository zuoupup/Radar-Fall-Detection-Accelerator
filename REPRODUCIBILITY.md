# Reproducibility

## Required implementation environment

- Windows Vivado 2025.1, SW build 6140274, IP build 6138677
- ZC702 board files (`xilinx.com:zc702:part0:1.4`)
- Target `xc7z020clg484-1`
- Python 3.6 or later for the dependency-free RTL/reference gates

The project-generation scripts reject a different Vivado release/build instead
of silently producing a new “gold” result. Always use a fresh clone and a new
`RADAR_BUILD_DIR`; an existing project is rejected.

## Complete voting-inclusive build

From the repository root in PowerShell:

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1
```

`run_all.ps1` creates timestamped build/report directories unless
`RADAR_BUILD_DIR` and `RADAR_REPORT_DIR` are provided. It performs, in order:

1. parameter packing and ROM hash checks;
2. deterministic voter-vector regeneration (`seed=260807`, 4,096 random cycles);
3. frozen five-checkpoint accuracy and numeric-ledger audits;
4. project and Xilinx IP generation;
5. output-voter XSim (4,363 vectors);
6. complete CDD -> CNN -> voter behavioral XSim;
7. independent full-path event/score verification;
8. clean synthesis, placement, route, and post-route physical optimization;
9. timing, route, DRC, methodology, utilization, and vectorless power reports;
10. routed-checkpoint voter hierarchy and final-output fan-in audit.

Expected final markers are:

```text
TEST_PASS output_voter vectors=4363
TEST_PASS voting_fullpath triggers=1 raw_score=-6 raw_hex=fa alarm=0 state_seen=111111111
IMPLEMENTATION_PASS
VOTER_NETLIST_AUDIT_PASS
RELEASE_GATE_PASS voting, full-path, implementation, and routed-netlist audit
```

The implementation gate requires zero setup/hold/pulse failing endpoints,
nonnegative WNS/WHS/WPWS, zero no-clock/constant-clock/unconstrained internal
objects, no unexpected DRC/methodology Error or Critical Warning, and the
frozen 0.265/0.159/0.105-W complete-design result. NSTD-1 and UCIO-1 are
accepted only as visible accelerator-core interface notices.

## Explicit complete-build commands

The wrapper is equivalent to the following Tcl sequence after setting unique
paths:

```powershell
$env:RADAR_BUILD_DIR = "$PWD\build\vivado-complete"
$env:RADAR_REPORT_DIR = "$env:RADAR_BUILD_DIR\reports"
$env:RADAR_EVENT_FILE = "$env:RADAR_REPORT_DIR\vivado_fullpath_events.csv"

vivado -mode batch -source fpga/scripts/create_project.tcl
vivado -mode batch -source fpga/scripts/run_voter_simulation.tcl
vivado -mode batch -source fpga/scripts/run_vivado_simulation.tcl
python algorithm/scripts/verify_fullpath_reference.py --events $env:RADAR_EVENT_FILE
vivado -mode batch -source fpga/scripts/run_implementation.tcl

$env:RADAR_DCP_PATH = "$env:RADAR_REPORT_DIR\CNN_top_postroute_physopt.dcp"
vivado -mode batch -source fpga/scripts/audit_voter_netlist.tcl
```

The generated IP contract is Weight ROM 144x122, BN ROM 15x157, Ping-Pong RAM
8x775, temporal RAM 32x128, and a 100-MHz input/output PLL. The 8x775 Ping-Pong
configuration is essential; the historical migrated 32x128 setting truncates
addresses/data and is not used.

## Standalone CDD-only and CNN-only builds

Run each boundary in a separate fresh PowerShell process so environment paths
cannot be reused accidentally:

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_stage_all.ps1 -Stage cdd
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_stage_all.ps1 -Stage cnn
```

`cdd_only_top` includes only the PLL/reset boundary and CDD RTL. `cnn_only_top`
includes only the PLL/reset boundary and Light-STNet with an external start.
Neither source file set contains the other algorithmic stage or the voter.
Both flows run behavioral latency simulation and independent synthesis,
implementation, timing, DRC/methodology, utilization, and vectorless power.

Expected frozen results are:

| Stage | Total/dynamic/static | Latency | WNS/WHS |
|---|---:|---:|---:|
| CDD-only | 0.213/0.107/0.106 W | 465.030 us | +0.434/+0.128 ns |
| CNN-only | 0.269/0.163/0.106 W | 2.305620 ms | +0.210/+0.057 ns |

The two standalone totals include separate PLL/static terms and are never
summed. The publication timing claim uses routed STA plus passing behavioral
latency regressions. No full-CNN SDF simulation claim is made.

## Frozen accuracy reproduction

The self-contained prediction-to-metric audit requires no third-party Python
package:

```bash
python algorithm/evaluation/verify_frozen_metrics.py
```

To regenerate predictions from checkpoints, install
`algorithm/evaluation/requirements-evaluation.txt`, provide the dataset so the
relative entries in `test_manifest/test2.txt` resolve, and use the two
`reproduce_*_predictions.py` scripts described in
[`algorithm/evaluation/README.md`](algorithm/evaluation/README.md). The dataset
is not redistributed.

## Report and manuscript-number verification

```bash
python reports/manuscript_basis/build_numeric_ledger.py
```

This reparses the released path/host-redacted power, timing, utilization, and
voter reports plus XSim events and prediction CSVs. It then regenerates
`numeric_ground_truth.json`, `NUMERIC_GROUND_TRUTH.md`,
`CALCULATION_LEDGER.md`, and `calculation_ledger.csv`.

Published reports are under `reports/golden_vivado_2025.1/{complete_voting,cdd_only,cnn_only}`.
Each `REPORT_PROVENANCE.sha256` maps the raw local report to the public copy.
Host and absolute command/checkpoint paths are the only sanitized fields;
numeric report content is unchanged.

## Board boundary

The repository contains a streaming accelerator core, not an authoritative
ZC702 I/O wrapper. The available materials do not establish safe pin locations,
I/O standards, or external interface delays. The release therefore preserves
NSTD-1/UCIO-1/TIMING-18 and does not downgrade them or claim a bitstream.
