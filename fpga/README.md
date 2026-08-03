# FPGA Artifacts

## Target

| Property | Value |
|---|---|
| Vivado | v2025.1 build 6140274 |
| Board | ZC702 (`xilinx.com:zc702:part0:1.4`) |
| FPGA | `xc7z020clg484-1` |
| Top | `CNN_top` |
| Simulation top | `tb_fullpath_latency_aligned` |
| PLL | 100 MHz input, 100 MHz output |

## Directory map

- `rtl/`: synthesizable accelerator RTL.
- `tb/`: full-path regression and portable IP behavioral models.
- `constraints/`: core clock constraint placeholder; no invented board pins.
- `mem/`: ROM COE files for Vivado and equivalent MEM files for portable sim.
- `scripts/create_project.tcl`: recreates the project and Xilinx IP.
- `scripts/run_vivado_simulation.tcl`: launches the full-path XSim regression.
- `scripts/run_implementation.tcl`: clean synthesis, implementation, strict
  timing/DRC/methodology checks, and report export.
- `scripts/run_all.ps1`: one-command Windows publication-gate runner.
- `scripts/run_portable_sim.sh`: tested Icarus regression.

## Important IP correction

`PINGPONG_RAM` must be 8 bits x 775 words. The source project's migrated 32 x
128 configuration is incompatible with the RTL ports and produces `0x33`
instead of the signed reference score `0xFA`. The repository Tcl generator uses
the corrected configuration.

## Clean rebuild result

The 2026-08-03 Vivado 2025.1 rebuild passes XSim and internal post-route
setup/hold/pulse-width timing. It uses 6,471 LUTs, 6,092 flip-flops, 7.5 BRAM
tiles, seven DSP blocks, and one PLL. Vectorless `report_power` gives 0.265 W
total (0.160 W dynamic and 0.105 W device static), including 0.103 W for the
PLL. This is the selected accelerator-core release result.

## Board integration

This is currently an accelerator-core top, not a ready-to-program ZC702 board
wrapper. `clk`, `rst_n`, the streaming data ports, and valid signals require
authoritative LOC, IOSTANDARD, and interface-delay constraints before bitstream
generation. The scripts do not suppress NSTD-1 or UCIO-1.

See the root [`REPRODUCIBILITY.md`](../REPRODUCIBILITY.md) for commands and the
root [`AUDIT_REPORT.md`](../AUDIT_REPORT.md) for the historical 0.268/0.269 W
and selected clean 0.265 W evidence boundaries.
