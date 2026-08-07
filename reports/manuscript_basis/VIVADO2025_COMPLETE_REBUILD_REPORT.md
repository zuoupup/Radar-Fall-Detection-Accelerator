# Vivado 2025.1 Complete Rebuild Report

## Gold decision

**PASS for the accelerator-core implementation boundary.** A project generated
from repository source in a new build directory completed behavioral
simulation, synthesis, placement, routing, post-route physical optimization,
routed timing, internal timing coverage, route checks, DRC/methodology review,
hierarchical utilization, vectorless power analysis, and explicit voter-netlist
auditing.

The only unclosed board-level items are the deliberately absent authoritative
LOC/IOSTANDARD and external interface-delay constraints.  Vivado therefore
reports NSTD-1, UCIO-1, and TIMING-18, and a bitstream is not claimed.  These
notices do not alter the internally timed accelerator-core result and are not
suppressed or severity-downgraded.

## Fixed environment

| Property | Gold value |
|---|---|
| Vivado | 2025.1 build 6140274 |
| IP build | 6138677 |
| Board part | `xilinx.com:zc702:part0:1.4` |
| Device | `xc7z020clg484-1` |
| Top | `CNN_top` |
| Input/output clock | 100 MHz / 100 MHz PLL |
| Build directory | Fresh local build; excluded from Git |
| Gold reports | `reports/golden_vivado_2025.1/complete_voting` |
| Build date | 2026-08-07 (Asia/Shanghai) |

`VIVADO_VERSION.txt` has SHA-256
`7f91516d0fdfb58360305226563b0dadc3e48984c90b4cd958824fdd24e67a21`.

## Rebuild sequence

The repository-relative Tcl/PowerShell flow performs:

1. `create_project.tcl`: new project and regenerated PLL/BRAM IP;
2. `run_voter_simulation.tcl`: 4,363-cycle voter reference match;
3. `run_vivado_simulation.tcl`: full CDD-to-CNN-to-voter XSim regression;
4. `run_implementation.tcl`: clean synthesis and implementation, post-route
   physical optimization, timing/route/DRC/methodology/power reports;
5. `audit_voter_netlist.tcl`: routed voter presence and final-output fan-in.

The first environment-path attempt and an initial CDD stage project missing
`pixel_ctrl.v` are preserved in `_rejected_*` directories and are not used as
gold evidence.  The successful run was regenerated after those defects were
fixed; no cached synthesis or implementation run was adopted.

## Functional status

- Voter unit XSim: PASS, 4,363/4,363 cycles.
- Complete system XSim: PASS, exactly one CDD trigger, all CNN states, raw
  signed score `-6`/`0xFA`, final voter alarm non-fall.
- Full processing interval through registered voter: 2.770680 ms.
- Software reference checker: PASS.
- Routed voter audit: PASS; 4 LUTs, 9 FFs, both final outputs driven through
  `u_output_voter`.

## Routed timing

| Check | Worst slack | Total violation | Failing/total endpoints |
|---|---:|---:|---:|
| Setup | +0.034 ns | 0.000 ns | 0 / 17,553 |
| Hold | +0.048 ns | 0.000 ns | 0 / 17,553 |
| Pulse width | +3.000 ns | 0.000 ns | 0 / 6,138 |

All user-specified internal timing constraints are met at 100 MHz.  The
separate `check_timing` audit reports zero no-clock registers, zero
constant-clock registers, and zero unconstrained internal endpoints.  The
10-ns target plus WNS implies a 100.34-MHz slack-derived bound, but this is not
presented as an independently closed Fmax run.

Raw local timing-report SHA-256 (mapped to the redacted public copy by
`REPORT_PROVENANCE.sha256`):
`11e6e68975a2c8234d733a359ebb709c24074ccc3c33f02f986dcc1290156296`.

## Resources

| LUT | FF | RAMB36 | RAMB18 | BRAM-tile equivalent | DSP48E1 | PLL |
|---:|---:|---:|---:|---:|---:|---:|
| 6,460 | 6,101 | 2 | 11 | 7.5 | 7 | 1 |

Dominant hierarchy: `u_CNN2D` uses 6,191 LUTs and 5,917 FFs; `u_bdd` uses 264
LUTs, 169 FFs, and all seven DSPs.  The voter's 4-LUT/9-FF implementation is
included in the top totals.  Utilization-report SHA-256:
`39e73cc4049b3f3283d96911ba618bfbaaa4f98ee6be85371c21e893b157cc56`.

## Power

Vivado reports 0.265 W total on-chip power, comprising 0.159 W dynamic and
0.105 W device static at the report's displayed precision.  The component
table includes 0.103 W PLL, 0.033 W clocks, 0.010 W BRAM, 0.007 W signals,
0.004 W slice logic, and 0.002 W DSP.  The hierarchy table reports 0.104 W for
`u_clk_wiz_0`, 0.051 W for `u_CNN2D`, and 0.004 W for `u_bdd`.

This is a Low-confidence, default-vectorless estimate with no VCD/SAIF
activity file, typical process, and 25 C ambient.  It is neither a board
measurement nor a continuous-workload average. Raw local power-report SHA-256
(mapped to the redacted public copy by `REPORT_PROVENANCE.sha256`):
`894cf89226108044a387338f6fca2405e1acc375a49b07aaeab714a0827e5ec2`.

## DRC and warnings

- Route status: fully routed; zero routing errors.
- DRC: NSTD-1/UCIO-1 arise because the released top is an accelerator core and
  no unverified board pin standards/locations were invented.
- Methodology: 12 TIMING-18 findings identify the same unmodeled external
  interface delays; the internal endpoint audit is complete.
- DPIR-1/LUTAR-1/SYNTH-9 warnings are retained in the methodology/timing
  reports and do not create a failing timed endpoint.
- No bitstream was generated because NSTD-1/UCIO-1 are legitimate blockers at
  the board-wrapper boundary.

## Standalone boundary builds

Two additional clean implemented projects use the same tool, part, 100-MHz
PLL, operating conditions, and vectorless methodology:

| Design | Excluded logic | Timing | Total/dynamic/static power |
|---|---|---|---|
| CDD-only | CNN and voter | WNS +0.434 ns, WHS +0.128 ns | 0.213 / 0.107 / 0.106 W |
| CNN-only | CDD and voter | WNS +0.210 ns, WHS +0.057 ns | 0.269 / 0.163 / 0.106 W |

Their reports are frozen under `reports/golden_vivado_2025.1/cdd_only` and
`reports/golden_vivado_2025.1/cnn_only`. Each standalone total includes its
own PLL/static term and therefore cannot be added to the other stage total.
The published CNN-only `SOURCE_FILESET.txt` contains neither `bdd.v`,
`frame_ctrl.v`, `pixel_ctrl.v`, `CNN_top.v`, nor `output_voter.v`. A final
clean rerun after enforcing that exact file boundary reproduced the same
2.305620-ms latency, +0.210/+0.057-ns WNS/WHS, and
0.269/0.163/0.106-W total/dynamic/static results.

## Disposition

The complete voting-inclusive reports above are the sole FPGA implementation
basis for the revised manuscript.  Vivado 2018.3/Virtex-7 material remains an
historical archive only.  Calculation boundaries and all displayed values are
controlled by `reports/manuscript_basis`.
