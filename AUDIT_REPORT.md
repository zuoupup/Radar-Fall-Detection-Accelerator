# Publication Artifact Audit

Audit date: 2026-08-08 (Asia/Shanghai)

## Decision

The sole FPGA basis for the revised manuscript is the clean Vivado 2025.1
ZC702 implementation in this repository. The historical Vivado 2018.3 project
targeted `xc7vx485tffg1157-1` and is retained only to document the original
target-device error. Its data are not mixed with the revised results.

The FPGA correction changes implementation values only. The network
architecture, 7.80-M MAC count, 99.71% floating-point accuracy, 99.43%
deployed A8/W4 per-channel accuracy, NN activation counts, and 65-nm ASIC
post-layout results remain unchanged.

## Audited implementation identity

| Property | Value |
|---|---|
| Tool | Vivado 2025.1 build 6140274; IP build 6138677 |
| Device / board | `xc7z020clg484-1` / ZC702 |
| Top | `CNN_top` |
| Clock | 100-MHz input/output PLL |
| Input | 16 × 62 × 50 unsigned 8-bit RDM samples per decision |
| Data precision | A8/W4, per-output-channel weight scaling, 12-bit fused bias |

## Sign-off result

| Check | Result |
|---|---:|
| Complete-path XSim | Pass; one CDD trigger, all NN states, valid final non-fall result |
| Complete latency | 2.770680 ms |
| Setup | WNS/TNS +0.034/0.000 ns; zero failing endpoints |
| Hold | WHS/THS +0.048/0.000 ns; zero failing endpoints |
| Pulse width | WPWS/TPWS 3.000/0.000 ns; zero failing endpoints |
| Internal constraint coverage | zero no-clock, constant-clock, or unconstrained internal endpoints |
| Route status | fully routed |
| Resources | 6,460 LUT; 6,101 FF; 2 RAMB36 + 11 RAMB18; 7 DSP; 13 I/O; 1 PLL |
| Power | 0.265 W total; 0.159 W dynamic; 0.105 W device static |

The total power is a post-route vectorless estimate with no VCD/SAIF and Low
confidence. The PLL contributes 0.103 W in the component report; the
hierarchical clock block rounds to 0.104 W. Independent report fields are
rounded, so displayed components need not sum exactly.

## Runnable processing boundaries

| Boundary | Power (total/dynamic/static) | Latency | Energy/window | Energy/RDM |
|---|---:|---:|---:|---:|
| CDD-only | 0.213/0.107/0.106 W | 0.465030 ms | 99.05139 uJ | 6.19071 uJ |
| CNN-only | 0.269/0.163/0.106 W | 2.305620 ms | 620.21178 uJ | 38.76324 uJ |
| Complete accepted path | 0.265/0.159/0.105 W | 2.770680 ms | 734.23020 uJ | 45.88939 uJ |

CDD-only and CNN-only are independent builds, each with its own PLL and device
static power; their totals are not additive. For 4,616 rejected and 3,439
accepted windows out of 8,055, the analytical path-weighted total is:

```text
[4616 × 99.05139 + 3439 × 734.23020] / (8055 × 16)
= 23.13966 uJ/RDM ≈ 23.14 uJ/RDM
```

The corresponding average processing latency is 90.58773 us/RDM. At a 10%
activation probability the analytical energy is 10.16058 uJ/RDM; the
arithmetic crossover with the displayed 9.8-uJ value of [13] is 9.0917%.
These comparisons exclude inter-window idle energy and remain subject to
different input and processing boundaries.

## Efficiency arithmetic

Using 1 MAC = 2 operations, 7.80 M MACs in 2.770680 ms gives 5.63039 GOPS.
The derived efficiencies are 21.25 GOPS/W and 0.87 GOPS/kLUT. Relative to the
same-device values used in the manuscript, the implementation has 13.2% higher
full-path power than 0.234 W, 17.1% lower GOPS/kLUT than [11], and 2.18× the
GOPS/kLUT of [13].

## Evidence map

- complete power, timing, utilization, route, and coverage reports:
  `reports/golden_vivado_2025.1/complete_voting/`;
- CDD-only and CNN-only reports:
  `reports/golden_vivado_2025.1/cdd_only/` and `cnn_only/`;
- event traces: `reports/rebuild/`;
- exact derivations: `reports/manuscript_basis/CALCULATION_LEDGER.md`;
- machine-readable values: `reports/manuscript_basis/numeric_ground_truth.json`;
- historical project: `archive/RADAR_FPGA_Vivado2018/`.

## Scope limitations

This is an accelerator-core artifact, not a board-ready wrapper. Authoritative
ZC702 LOC, IOSTANDARD, and external I/O-delay constraints are unavailable, so
no bitstream is claimed. The radar dataset is not redistributed. Current
Vivado DCP/SDF/netlists, caches, and waveforms are excluded from Git; sanitized
reports and their provenance hashes are retained.
