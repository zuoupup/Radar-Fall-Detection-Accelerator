# Vivado 2025.1 Complete Rebuild Report

## Scope

The design was rebuilt from repository RTL, constraints, memory initialization
files, and generated IP with Vivado 2025.1 build 6140274 for
`xc7z020clg484-1` at 100 MHz. Functional simulation, synthesis, routed
implementation, timing, utilization, power, route status, and internal
constraint coverage were rerun from a clean project.

The historical Vivado 2018.3 project targets `xc7vx485tffg1157-1` and is
archive-only. It contributes no revised FPGA value.

## Complete implementation result

| Item | Result |
|---|---:|
| Complete-path XSim | Pass |
| Complete latency | 2.770680 ms |
| LUT / FF | 6,460 / 6,101 |
| BRAM | 2 RAMB36 + 11 RAMB18 = 7.5 tiles |
| DSP / I/O / PLL | 7 / 13 / 1 |
| Setup | WNS +0.034 ns; TNS 0; zero failing endpoints |
| Hold | WHS +0.048 ns; THS 0; zero failing endpoints |
| Pulse width | WPWS 3.000 ns; TPWS 0; zero failing endpoints |
| Power | 0.265 W total; 0.159 W dynamic; 0.105 W static |
| Route / internal coverage | fully routed; zero uncovered internal endpoints |

The power estimate is vectorless, uses no VCD/SAIF, and has Low confidence.
It is not a board measurement.

## Independent stage implementations

| Boundary | Total/dynamic/static | Latency | Total energy/RDM |
|---|---:|---:|---:|
| CDD-only | 0.213/0.107/0.106 W | 0.465030 ms | 6.19 uJ |
| CNN-only | 0.269/0.163/0.106 W | 2.305620 ms | 38.76 uJ |

Each standalone implementation includes its own PLL and device-static term,
so the two totals are not additive. Accepted windows use the measured complete
path rather than a sum of standalone stages.

## Evidence

- complete reports: `reports/golden_vivado_2025.1/complete_voting/`;
- CDD-only reports: `reports/golden_vivado_2025.1/cdd_only/`;
- CNN-only reports: `reports/golden_vivado_2025.1/cnn_only/`;
- XSim events: `reports/rebuild/`;
- exact arithmetic: `CALCULATION_LEDGER.md`;
- machine-readable values: `numeric_ground_truth.json`.

The complete report directory name is retained for script compatibility. It is
the general implementation basis, not a separate manuscript contribution.

## Board-level limitation

No authoritative LOC, IOSTANDARD, or external I/O-delay constraints are
available for the accelerator-core interface. NSTD-1, UCIO-1, and TIMING-18
are therefore retained as scope notices, and no bitstream is claimed.
