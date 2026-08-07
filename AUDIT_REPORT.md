# Voting-Complete Publication Audit

Audit date: 2026-08-07 (Asia/Shanghai)

## Decision

The repository artifact is accepted for publication at the accelerator-core
boundary. The current RTL, software voter, deterministic vectors, XSim trace,
routed netlist, Vivado reports, numeric ledger, and revised-manuscript values
describe the same sliding 3-of-5 output-voting system.

The project is not presented as a ready-to-program ZC702 board design. Safe
LOC/IOSTANDARD and external interface-delay constraints were not available, so
the report set retains NSTD-1, UCIO-1, and TIMING-18 and no bitstream is claimed.

## Architecture correction

The repository state at the start of this audit contained no voting RTL,
top-level voting instance, voting source in the Vivado file set, or voter in
the old synthesis hierarchy. This is audit class D: the manuscript described an
FPGA output voter that the public implementation did not contain.

The release adds `output_voter.v`, connects the raw signed NN score and valid
signal in `CNN_top`, and exposes only the registered `fall_alarm` and
`fall_alarm_valid` as final results. The implementation follows the recovered
evaluation contract: valid-output-driven sliding window, five samples, three
votes, raw first four, no update on invalid gaps, and reset-cleared history.
The complete FPGA results were regenerated after this correction; no historical
report is represented as voting-inclusive.

Evidence:

- [`VOTING_REQUIREMENT_TRACE.md`](reports/manuscript_basis/VOTING_REQUIREMENT_TRACE.md)
- [`VOTING_IMPLEMENTATION_AUDIT.md`](reports/manuscript_basis/VOTING_IMPLEMENTATION_AUDIT.md)
- [`VOTING_RTL_VERIFICATION_REPORT.md`](reports/manuscript_basis/VOTING_RTL_VERIFICATION_REPORT.md)
- [`VIVADO2025_COMPLETE_REBUILD_REPORT.md`](reports/manuscript_basis/VIVADO2025_COMPLETE_REBUILD_REPORT.md)

## Functional and netlist status

- voter unit XSim: 4,363/4,363 cycles pass, seed 260807;
- full-path XSim: one CDD trigger, every CNN state, raw signed score -6/`0xFA`,
  registered non-fall output;
- routed hierarchy: `CNN_top/u_output_voter` present as 4 LUTs and 9 FFs;
- final-output fan-in: both `fall_alarm` and `fall_alarm_valid` trace through
  the voter instance;
- valid gaps and reset-in-window behavior are covered by the deterministic and
  randomized vectors.

## Complete Vivado 2025.1 gold basis

| Property | Result |
|---|---:|
| Device / clock | `xc7z020clg484-1` / 100 MHz |
| Timing | WNS +0.034 ns; WHS +0.048 ns; WPWS +3.000 ns; zero failures |
| Resources | 6,460 LUT; 6,101 FF; 7.5 BRAM; 7 DSP; 1 PLL |
| Power | 0.265 W total; 0.159 W dynamic; 0.105 W static |
| Processing latency | 2.770680 ms/decision including 10-ns voter update |

All routed reports are from a clean project generated with Vivado 2025.1 SW
build 6140274 and IP build 6138677. Internal `check_timing` coverage is zero for
no-clock, constant-clock, and unconstrained internal objects; route status has
zero routing errors. Power is a Low-confidence default-vectorless estimate
without VCD/SAIF, not a board measurement.

## Stage power boundary

CDD-only and CNN-only are independent implemented designs that remove the
other algorithmic stages from the source file set. Each includes its own PLL
and static term. The verified results are 0.213 W/465.030 us and
0.269 W/2.305620 ms, respectively. They are used separately and are never
added. The strict CNN-only inventory contains no `bdd.v`, `frame_ctrl.v`,
`pixel_ctrl.v`, or `output_voter.v`. The complete accepted path is
0.265 W/2.770680 ms.

The manuscript's energy plot uses total energy consistently:

- CDD-only: 6.19 uJ/RDM;
- CNN-only: 38.76 uJ/RDM;
- complete accepted path: 45.89 uJ/RDM;
- analytical workload average: 23.14 uJ/RDM at `p=3439/8055`.

The value 0.11 W is not standalone CDD total power. Dynamic, static, and total
numbers are not mixed. Full arithmetic and source paths are in the
[`numeric ledger`](reports/manuscript_basis/NUMERIC_GROUND_TRUTH.md).

## Accuracy and quantization correction

The executable configuration uses one weight scale per output channel rather
than one scale per convolution group. The artifact and paper therefore use
**per-channel** terminology. Five released checkpoints and their prediction
CSVs reproduce the reported test-list-stream voting metrics. The deployed
A8/W4 per-channel checkpoint gives 99.783862%; the per-tensor result is an
ablation. The lexicographic test-list stream is not mislabeled as a continuous
wall-clock event sequence.

## Historical separation

The `archive/RADAR_FPGA_Vivado2018` directory preserves the original Vivado
2018.3 project targeting `xc7vx485tffg1157-1`. Its Virtex-7 reports, including
the old 0.302-W context, are archival only. They are not averaged with or used
to replace the complete Vivado 2025.1/ZC702 results.

## Release exclusions

The current Vivado 2025.1 release area excludes the radar dataset, Vivado
caches/runs, DCP, SDF, generated timing netlists, waveforms, bitstreams,
credentials, and local absolute paths. Published `.rpt` files have only host
and local path fields redacted; raw and public hashes are paired in
`REPORT_PROVENANCE.sha256`. The separately labeled historical Vivado 2018.3
archive intentionally retains its earlier routed DCP as provenance evidence.
