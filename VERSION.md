# Version Record

| Field | Value |
|---|---|
| Release line | `v2.0.0` complete ZC702 implementation artifact |
| Repository | `https://github.com/zuoupup/Radar-Fall-Detection-Accelerator` |
| License | MIT |
| Algorithm configuration | Light-STNet channels `[[1,4,8,16,32],[32,32,32]]`; 16 × 62 × 50 input; A8/W4 per-output-channel weights |
| Vivado target | v2025.1 win64, build 6140274; IP build 6138677 |
| Board / device | ZC702 / `xc7z020clg484-1` |
| Clock | `clk_wiz_0` PLL, 100 MHz input and output |
| Complete-path simulation | CDD 0.465031 ms; NN 2.305619 ms; final result valid at 2.770680 ms |
| Routed timing | WNS +0.034 ns; WHS +0.048 ns; WPWS 3.000 ns; zero failing endpoints |
| Resources | 6,460 LUT; 6,101 FF; 7.5 BRAM tiles; 7 DSP; 13 I/O; 1 PLL |
| Power | 0.265 W total, 0.159 W dynamic, 0.105 W static; vectorless, Low confidence |
| Model accuracy | 99.71% floating point; 99.43% deployed A8/W4 per-channel; unchanged by FPGA rebuild |
| Bitstream | Out of scope; authoritative board I/O constraints are unavailable |

See [`AUDIT_REPORT.md`](AUDIT_REPORT.md) for the evidence decision and
[`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) for the rebuild flow.
