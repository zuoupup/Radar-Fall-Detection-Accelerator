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
| Full accepted + voter | 0.265 | 0.159 | 0.105 | 2.770680 ms | 45.89 | Low |
| Analytical workload average | path-weighted | N/A | N/A | 90.59 us/RDM | 23.14 | derived |

All power reports use Vivado 2025.1 default vectorless propagation, no
simulation activity file, 25 C ambient, and report **Low** confidence.

## Energy and efficiency values used in the manuscript

| Value | Gold display |
|---|---|
| CDD/CNN/full latency per RDM | 29.06 / 144.10 / 173.17 us |
| CDD/CNN/full total energy per RDM | 6.19 / 38.76 / 45.89 uJ |
| Workload average (p=3439/8055) | 23.14 uJ/RDM; 90.59 us/RDM |
| GOPS / GOPS/W / GOPS/kLUT | 5.63 / 21.25 / 0.87 |
| p=10% / 9.8-uJ crossover | 10.16 uJ/RDM / 9.09% |
| LUT ratios vs TCAS-I / IoTJ | 1.79x / 2.08x |
| FF ratios vs TCAS-I / IoTJ | 3.39x / 2.65x |
| FP accuracy gain vs TCAS-I / IoTJ | 1.22 / 0.56 percentage points |
| A8/W4 PC gain vs TCAS-I / IoTJ | 1.86 / 1.20 percentage points |
| Workload avg vs always-full | 49.6% less; 1.98x RDM/J |

## Frozen checkpoint accuracy audit

The table below applies the exact software/RTL contract: global valid-output
stream, 5-sample window, threshold 3, raw output during the first four valid
samples, and no update during invalid gaps.  `TP/TN/FP/FN` are listed in that
order.  The public test-list order is the evaluation stream; it is not claimed
to be a reconstructed wall-clock sequence.

| Checkpoint/config | Correct | Accuracy % | Precision % | Recall % | Specificity % | F1 % | TP/TN/FP/FN |
|---|---|---|---|---|---|---|---|
| FP32 epoch197 | 1376/1388 | 99.135447 | 97.206704 | 99.428571 | 99.036609 | 98.305085 | 348/1028/10/2 |
| A8/W8 per-channel | 1385/1388 | 99.783862 | 99.713467 | 99.428571 | 99.903661 | 99.570815 | 348/1037/1/2 |
| A8/W4 per-channel | 1385/1388 | 99.783862 | 99.713467 | 99.428571 | 99.903661 | 99.570815 | 348/1037/1/2 |
| A8/W8 per-tensor | 1386/1388 | 99.855908 | 100.000000 | 99.428571 | 100.000000 | 99.713467 | 348/1038/0/2 |
| A8/W4 per-tensor | 1386/1388 | 99.855908 | 100.000000 | 99.428571 | 100.000000 | 99.713467 | 348/1038/0/2 |
