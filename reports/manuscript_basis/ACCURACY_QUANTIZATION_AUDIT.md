# Accuracy and Quantization Boundary Audit

## Manuscript accuracy values

The FPGA rebuild does not change the network evaluation protocol or its
results. The revised manuscript therefore retains:

- floating-point accuracy: **99.71%**;
- deployed A8/W4 per-channel accuracy: **99.43%**;
- W8-to-W4 accuracy loss: **0.28 percentage points**.

These values retain the paper's original evaluation protocol and are not
recalculated from the FPGA implementation reports.

## Implemented quantization terminology

The deployed weights use **per-output-channel** scaling, not one scale per
convolution group. Light-STNet has eight quantized layers and 157
output-channel/bias entries.

| Quantity | Per-tensor | Per-channel |
|---|---:|---:|
| 3-bit scale assignments | 8 | 157 |
| Scale metadata | 24 bits | 471 bits |
| 157 × 12-bit biases | 1,884 bits | 1,884 bits |
| Native bias + scale | 1,908 bits | 2,355 bits |
| Native increase | — | 447 bits (23.43%) |

The implemented common engine already stores each 3-bit scale code beside its
12-bit bias in a fixed 157 × 15-bit memory. Per-tensor and per-channel modes
therefore use the same physical memory interface and scaling datapath; only the
stored scale assignments differ. No extra LUT, FF, BRAM, DSP, or arithmetic
unit is added between those modes.
