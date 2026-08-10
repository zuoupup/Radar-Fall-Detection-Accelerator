# Numeric Ground Truth

## FPGA implementation

| LUT | FF | BRAM tiles | DSP | Target | WNS | WHS | WPWS |
|---|---|---|---|---|---|---|---|
| 6460 | 6101 | 7.5 | 7 | 100 MHz | 0.034 ns | 0.048 ns | 3.000 ns |

The BRAM total is `2 RAMB36 + 11/2 RAMB18 = 7.5` tiles.  The slack-derived
100.34-MHz value is not a separately closed Fmax run; the signed-off target is
100 MHz.

## Stage/path power and latency

| Boundary | Total W | Dynamic W | Static W | Latency/window | Total uJ/RDM | Confidence |
|---|---|---|---|---|---|---|
| CDD-only standalone | 0.213 | 0.107 | 0.106 | 465.030 us | 6.19 | Low |
| CNN-only standalone | 0.269 | 0.163 | 0.106 | 2.305620 ms | 38.76 | Low |
| Full accepted path | 0.265 | 0.159 | 0.105 | 2.770680 ms | 45.89 | Low |
| Analytical workload average | path-weighted | N/A | N/A | 90.59 us/RDM | 23.14 | derived |

All power reports use Vivado 2025.1 default vectorless propagation, no
simulation activity file, 25 C ambient, and report **Low** confidence.

## Energy and efficiency values used in the manuscript

| Value | Manuscript display |
|---|---|
| CDD/CNN/full latency per RDM | 29.06 / 144.10 / 173.17 us |
| CDD/CNN/full total energy per RDM | 6.19 / 38.76 / 45.89 uJ |
| Workload average (p=3439/8055) | 23.14 uJ/RDM; 90.59 us/RDM |
| GOPS / GOPS/W / GOPS/kLUT | 5.63 / 21.25 / 0.87 |
| p=10% / 9.8-uJ crossover | 10.16 uJ/RDM / 9.09% |
| LUT ratios vs TCAS-I / IoTJ | 1.79x / 2.08x |
| FF ratios vs TCAS-I / IoTJ | 3.39x / 2.65x |
| FP accuracy gain vs TCAS-I / IoTJ | 1.79 / 1.13 percentage points |
| A8/W4 group-wise gain vs TCAS-I / IoTJ | 1.51 / 0.85 percentage points |
| Workload avg vs always-full | 49.6% less; 1.98x RDM/J |

## Accuracy scope

The FPGA rebuild does not alter the manuscript's 99.71% floating-point and
99.43% deployed A8/W4 group-wise results. Accuracy is outside the FPGA report
ledger and retains the manuscript's original evaluation protocol.
