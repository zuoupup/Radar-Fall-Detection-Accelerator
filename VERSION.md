# Version Record

| Field | Value |
|---|---|
| Release status | `v1.0.0` |
| Git tag | `v1.0.0` |
| Git commit | The commit referenced by the annotated `v1.0.0` tag |
| Repository | `https://github.com/zuoupup/Radar-Fall-Detection-Accelerator` |
| License | MIT |
| Algorithm configuration | Light-STNet channels `[[1,4,8,16,32],[32,32,32]]`; 16 x 62 x 50 input; A8/W4 |
| RTL source date | Staged 2026-08-03; logic preserved, with release-only line-ending/trailing-whitespace cleanup; `CNN_top` includes the existing PLL/top integration |
| Vivado target | v2025.1 win64, build 6140274 |
| Board / device | ZC702 / `xc7z020clg484-1` |
| Synthesis/simulation top | `CNN_top` / `tb_fullpath_latency_aligned` |
| Clock | `clk_wiz_0` PLL, 100 MHz input -> 100 MHz output |
| Xilinx IP | Clocking Wizard 6.0; Block Memory Generator 8.4 |
| Verified functional result | Portable and XSim: one trigger; all NN stages; signed output -6 (`0xFA`); XSim full interval 2.770671 ms |
| Clean Vivado timing | Corrected source passes internal setup/hold/pulse checks: WNS 0.000 ns, WHS 0.021 ns, WPWS 3.000 ns, zero failing endpoints |
| Selected Vivado power | 0.265 W total (0.160 W dynamic, 0.105 W static), including PLL; Low-confidence vectorless estimate |
| Bitstream | Out of scope for the accelerator-core release; board I/O constraints intentionally not claimed |

See [`AUDIT_REPORT.md`](AUDIT_REPORT.md) for the source/report correspondence
failure and [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) for the release gate.
