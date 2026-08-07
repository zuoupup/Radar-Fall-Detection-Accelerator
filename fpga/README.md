# FPGA Artifacts

## Target

| Property | Value |
|---|---|
| Vivado | v2025.1 build 6140274; IP build 6138677 |
| Board / FPGA | ZC702 / `xc7z020clg484-1` |
| Top | `CNN_top` |
| Complete simulation top | `tb_voting_fullpath` |
| PLL | 100 MHz input, 100 MHz output |
| Final interface | registered `fall_alarm` and `fall_alarm_valid` |

## Directory map

- `rtl/`: synthesizable CDD, Light-STNet, final decision logic, and standalone
  tops;
- `tb/`: unit, complete-path, CDD-only, and CNN-only regressions;
- `constraints/`: core timing constraints; no invented board pins;
- `mem/`: ROM COE files and portable-simulation MEM files;
- `scripts/create_project.tcl`: clean project and Xilinx-IP generation;
- `scripts/run_vivado_simulation.tcl`: complete-path XSim regression;
- `scripts/run_implementation.tcl`: synthesis, route, timing/power checks, and
  report export;
- `scripts/run_all.ps1`: one-command complete implementation flow;
- `scripts/run_stage_all.ps1`: independent CDD-only or CNN-only flow;
- `scripts/run_portable_sim.sh`: Icarus regression.

The source contains `output_voter.v` as the final registered decision block;
its behavior is verified inside the unit and complete-path regression. This is
an implementation detail of the system described in the manuscript, not a
separate performance claim.

## Clean rebuild result

The Vivado 2025.1 complete implementation passes XSim and routed internal
setup/hold/pulse-width timing. It uses 6,460 LUTs, 6,101 FFs, 7.5 BRAM tiles,
seven DSPs, 13 I/Os, and one PLL. Routed timing is WNS +0.034 ns, WHS +0.048 ns,
and WPWS 3.000 ns, with zero failing endpoints.

Vectorless `report_power` gives 0.265 W total, 0.159 W dynamic, and 0.105 W
device static, including a 0.103-W PLL component. The complete-path simulated
latency is 2.770680 ms.

## Standalone boundaries

The CDD-only file set omits the CNN source, while the CNN-only file set omits
the CDD source. Each independently runnable top retains its own PLL and reset
synchronizer. Their total power values must not be added because that would
duplicate clock-management and static power.

## Board integration

This is an accelerator-core top, not a ready-to-program ZC702 wrapper. `clk`,
`rst_n`, streaming data, and result ports require authoritative LOC,
IOSTANDARD, and interface-delay constraints before bitstream generation. The
scripts do not suppress NSTD-1, UCIO-1, or TIMING-18.

See [`REPRODUCIBILITY.md`](../REPRODUCIBILITY.md) for commands and
[`AUDIT_REPORT.md`](../AUDIT_REPORT.md) for the evidence boundary.
