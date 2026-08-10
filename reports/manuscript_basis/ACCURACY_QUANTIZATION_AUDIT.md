# Accuracy and Quantization Boundary Audit

## Manuscript accuracy values

The FPGA rebuild does not change the network evaluation protocol or its
results. The revised manuscript therefore retains:

- floating-point accuracy: **99.71%**;
- deployed A8/W4 group-wise accuracy: **99.43%**;
- W8-to-W4 accuracy loss: **0.28 percentage points**.

These values retain the paper's original evaluation protocol and are not
recalculated from the FPGA implementation reports.

## Implemented quantization terminology

The deployed weights use **group-wise** scaling: all weights within a
convolution group share one scale factor, while different groups are
quantized independently. Light-STNet has eight quantized layers, 26
group-scale assignments (`1 + 1 + 2 + 4 + 8 + 8 + 1 + 1`), and 157 bias
entries.

| Quantity | Per-tensor | Group-wise |
|---|---:|---:|
| 3-bit scale assignments | 8 | 26 |
| Scale metadata | 24 bits | 78 bits |
| 157 × 12-bit biases | 1,884 bits | 1,884 bits |
| Native bias + scale | 1,908 bits | 1,962 bits |
| Native increase | — | 54 bits (2.83%) |

The implemented common engine stores the applicable 3-bit group-scale code
beside each 12-bit bias in a fixed 157 × 15-bit memory. Per-tensor and
group-wise modes therefore use the same physical memory interface and scaling
datapath; only the stored scale assignments differ. No extra LUT, FF, BRAM,
DSP, or arithmetic unit is added between those modes.
