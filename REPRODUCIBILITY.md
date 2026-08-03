# Reproducibility

## Verified functional regressions

Both the portable behavioral-IP flow and Vivado XSim were run end-to-end from
this staging directory. Each produces one CDD trigger, traverses every
Light-STNet state, and returns signed int8 -6 (`0xFA`). The clean XSim intervals
are 0.465031 ms for CDD, 2.305620 ms for the NN, and 2.770671 ms end-to-end under
the stated active-processing convention.

Requirements:

- Python 3.6 or later (standard library only for this flow)
- Icarus Verilog 12.0

Run from the repository root:

```bash
IVERILOG=/path/to/iverilog VVP=/path/to/vvp \
  bash fpga/scripts/run_portable_sim.sh
```

The command performs three checks:

1. `pack_hardware_parameters.py` regenerates the COE/MEM files from
   `algorithm/exported_params` and rejects any range, layout, scale, or hash
   mismatch.
2. The SystemVerilog testbench streams the 16-frame sample through CDD and then
   all Light-STNet layers with no arbitrary inter-frame gap.
3. `verify_fullpath_reference.py` checks the input/ROM hashes, recomputes the
   CDD decision and final quantized score, and compares them with the RTL event
   CSV.

Expected artifacts:

```text
reports/rebuild/portable_fullpath.log
reports/rebuild/portable_fullpath_events.csv
```

## Vivado clean rebuild publication gate

The following flow targets Vivado v2025.1 build 6140274 on Windows. Put
`vivado` on `PATH`, start in a clean clone/staging directory, and optionally set
`RADAR_BUILD_DIR` to an empty build location.

PowerShell:

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1
```

`run_all.ps1` selects a fresh timestamped build path unless
`RADAR_BUILD_DIR` is already set. The equivalent explicit commands are shown
below for CMD.

CMD:

```bat
set RADAR_BUILD_DIR=%CD%\build\vivado-clean
vivado -mode batch -source fpga/scripts/create_project.tcl
vivado -mode batch -source fpga/scripts/run_vivado_simulation.tcl
vivado -mode batch -source fpga/scripts/run_implementation.tcl
```

The scripts use repository-relative source paths and regenerate:

- `Weight_Rom`: 144 x 122, initialized from `weights_all.coe`
- `BN_Rom`: 15 x 157, initialized from `BN_all.coe`
- `PINGPONG_RAM`: 8 x 775
- `CONV1D_RAM`: 32 x 128
- `clk_wiz_0`: PLL, 100 MHz input and output

Reports are written to `reports/rebuild/vivado_2025.1/`. The implementation
script stops on setup/hold/pulse violations, uncovered internal timing,
unexpected DRC/methodology Error or Critical Warning, or a total on-chip power
value other than 0.265 W. Because this target is an accelerator core, NSTD-1,
UCIO-1, and exactly 19 TIMING-18 top-interface findings are emitted as explicit
scope notices. Their original report severities are not changed.

This exact sequence was run from a new timestamped build directory on
2026-08-03. XSim passed, and the corrected-source post-route-phys-opt result has
setup WNS/TNS 0.000/0.000 ns, hold WHS 0.021 ns, pulse-width WPWS 3.000 ns, and
zero failing endpoints. Internal `check_timing` coverage is complete and all
12,087 routable nets are fully routed.

The same open run reports the selected 0.265 W total on-chip power (0.160 W
dynamic, 0.105 W device static). Publishable report copies are under
`reports/golden_vivado_2025.1/`. Local host/output-path metadata is redacted and
line endings/trailing whitespace are normalized; `REPORT_PROVENANCE.sha256`
maps the raw report hashes to the published copies.

## Board implementation limitation

`CNN_top_core.xdc` intentionally contains no invented ZC702 pin mapping. The
source audit found no authoritative board interface mapping for the streaming
`din`, `din_valid`, `dout`, and `dout_valid` ports. Consequently, a valid board
bitstream would require an integration wrapper and verified LOC, IOSTANDARD,
and interface input/output-delay constraints. Board bitstream generation is
outside this accelerator-core release scope. Do not downgrade NSTD-1 or UCIO-1
to force it.

## Algorithm environment limitation

The custom quantization implementation and QAT orchestration are intentionally
excluded. The remaining network/export reference source uses PyTorch, NumPy,
and torchsummary, but exact historical package, CUDA, cuDNN, dataset, and
matching checkpoint versions could not be established. They are not part of
the verified quick flow; the portable parameter/reference checks remain exact
and dependency-free.
