# FPGA Artifacts

| Property | Gold value |
|---|---|
| Vivado | 2025.1 SW build 6140274, IP build 6138677 |
| Board/device | ZC702 / `xc7z020clg484-1` |
| Top | `CNN_top` |
| Clock | 100-MHz input -> PLL -> 100-MHz accelerator clock |
| Final outputs | registered `fall_alarm`, `fall_alarm_valid` from `u_output_voter` |

## Directory map

- `rtl/`: synthesizable CDD, Light-STNet, output voter, and standalone tops.
- `tb/`: complete-path, voter, CDD-only, and CNN-only behavioral regressions.
- `constraints/`: core clock constraint; no invented board pins/I/O delays.
- `mem/`: deployed ROM COE/MEM images.
- `scripts/create_project.tcl`: clean voting-complete project and IP generation.
- `scripts/run_voter_simulation.tcl`: deterministic 4,363-vector unit test.
- `scripts/run_vivado_simulation.tcl`: CDD -> CNN -> voter XSim regression.
- `scripts/run_implementation.tcl`: strict synthesis/implementation/report gate.
- `scripts/audit_voter_netlist.tcl`: routed voter presence and output-fan-in audit.
- `scripts/run_all.ps1`: complete release gate.
- `scripts/run_stage_all.ps1`: independent CDD-only or CNN-only build.

## Voting interface

`CNN2D` produces a signed 8-bit score and a valid pulse. `output_voter` maps a
strictly positive score to fall, advances only on valid pulses, passes the
first four raw decisions, then returns the 3-of-5 sliding majority. Its output
is registered one 100-MHz cycle after the raw score. CDD-rejected windows do
not inject negative samples; they create no valid update.

## Clean result

The voting-inclusive build passes full-path XSim, routed voter connectivity,
internal timing at 100 MHz, and route checks. It uses 6,460 LUTs, 6,101 FFs,
7.5 BRAM tiles, seven DSPs, and one PLL. The voter itself is retained as 4 LUTs
and 9 FFs. The Low-confidence default-vectorless power result is 0.265 W total,
0.159 W dynamic, and 0.105 W static.

## Standalone source boundaries

`rtl/standalone/cdd_only_top.v` is built with `bdd.v`, `frame_ctrl.v`, and
`pixel_ctrl.v` only; no CNN or voter source is in that project. The CNN-only
project excludes CDD and voter source and exposes an independent `cnn_start`.
Both retain a PLL/reset boundary and have separate clean implementation
reports. See [`REPRODUCIBILITY.md`](../REPRODUCIBILITY.md).

## IP and board limits

The Ping-Pong RAM is 8x775, matching RTL addresses 0--774. The historical
32x128 migration is incorrect and not used. The release is an accelerator core,
not a safe ZC702 board wrapper: LOC, IOSTANDARD, and external I/O delays require
authoritative integration information. NSTD-1/UCIO-1/TIMING-18 are retained,
and no bitstream is claimed.
