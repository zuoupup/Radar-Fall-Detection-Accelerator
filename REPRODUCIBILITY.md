# Reproducibility

## Verified boundaries

All revised FPGA values use Vivado 2025.1 build 6140274 on
`xc7z020clg484-1` at 100 MHz. The complete path, CDD-only path, and CNN-only
path are separately implemented and reported.

| Boundary | Simulation interval | Total/dynamic/static power |
|---|---:|---:|
| CDD-only | 0.465030 ms | 0.213/0.107/0.106 W |
| CNN-only | 2.305620 ms | 0.269/0.163/0.106 W |
| Complete accepted path | 2.770680 ms | 0.265/0.159/0.105 W |

Each standalone design includes its own PLL and device-static term. The two
standalone totals are therefore not additive.

## Dependency-free checks

Python 3.6 or later is sufficient for the numeric ledger:

```bash
python reports/manuscript_basis/build_numeric_ledger.py
```

The script reparses the published power, utilization, timing, and event files;
checks the expected report-visible values; and regenerates
`NUMERIC_GROUND_TRUTH.md`, `CALCULATION_LEDGER.md`,
`numeric_ground_truth.json`, and `calculation_ledger.csv`.

The portable behavioral-IP regression additionally requires Icarus Verilog
12.0:

```bash
IVERILOG=/path/to/iverilog VVP=/path/to/vvp \
  bash fpga/scripts/run_portable_sim.sh
```

It regenerates the ROM images, streams one 16-frame input through the complete
RTL path, and checks the CDD decision, network state traversal, signed score,
and final registered result.

## Vivado complete rebuild

On Windows with Vivado 2025.1 build 6140274 on `PATH`:

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1
```

The default build directory is a new timestamped path. It can be overridden
with `RADAR_BUILD_DIR`; report output can be overridden with
`RADAR_REPORT_DIR`. The flow regenerates these IP blocks from repository data:

- `Weight_Rom`: 144 × 122, initialized from `weights_all.coe`;
- `BN_Rom`: 15 × 157, initialized from `BN_all.coe`;
- `PINGPONG_RAM`: 8 × 775;
- `CONV1D_RAM`: 32 × 128;
- `clk_wiz_0`: 100-MHz input/output PLL.

Equivalent main stages are:

```text
vivado -mode batch -source fpga/scripts/create_project.tcl
vivado -mode batch -source fpga/scripts/run_vivado_simulation.tcl
vivado -mode batch -source fpga/scripts/run_implementation.tcl
```

Independent stage builds are run with:

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_stage_all.ps1 -Stage cdd
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_stage_all.ps1 -Stage cnn
```

## Release gates

The complete implementation must satisfy all of the following:

- complete-path functional simulation passes;
- routed setup, hold, and pulse-width checks have zero failing endpoints;
- internal no-clock, constant-clock, and unconstrained-endpoint counts are zero;
- all routable nets are fully routed;
- utilization equals 6,460 LUTs, 6,101 FFs, 7.5 BRAM tiles, and 7 DSPs;
- total on-chip power equals 0.265 W under the recorded vectorless boundary.

Published reports are under
`reports/golden_vivado_2025.1/`. The complete implementation currently uses the
internal directory name `complete_voting`; CDD-only and CNN-only reports use
their respective directories. Raw-to-public hashes are recorded in each
`REPORT_PROVENANCE.sha256`.

## Power and board limitations

No VCD/SAIF activity file was used. The power reports use default/vectorless
propagation, report **Low** confidence, and include device static and the PLL.
They are not board measurements or workload-average power traces.

`CNN_top_core.xdc` intentionally contains no invented ZC702 pin mapping. A
board bitstream requires an integration wrapper and verified LOC, IOSTANDARD,
and external input/output-delay constraints. NSTD-1, UCIO-1, and TIMING-18 are
retained as explicit interface-scope notices.

## Accuracy scope

The FPGA rebuild does not redefine network accuracy. The manuscript retains
99.71% floating-point and 99.43% deployed A8/W4 per-channel accuracy. These
values are unchanged manuscript evaluation results and are not recalculated
from the FPGA implementation reports.
