# Version Record

| Field | Value |
|---|---|
| Release | `v2.0.0` voting-complete manuscript artifact |
| Release date | 2026-08-07 |
| Repository | `https://github.com/zuoupup/Radar-Fall-Detection-Accelerator` |
| License | MIT |
| Model | Light-STNet `[[1,4,8,16,32],[32,32,32]]`; 16x62x50 input; deployed A8/W4 per-channel |
| Voting | Sliding 3-of-5 valid-output stream; raw first four; signed score > 0; registered 10-ns update |
| Vivado | 2025.1 SW build 6140274, IP build 6138677 |
| Board/device | ZC702 / `xc7z020clg484-1` |
| Top / simulation | `CNN_top` / `tb_fullpath_latency_aligned` |
| Clock | `clk_wiz_0` PLL, 100 MHz input -> 100 MHz output |
| Complete timing | WNS +0.034 ns; WHS +0.048 ns; WPWS +3.000 ns; zero failing endpoints |
| Complete resources | 6,460 LUT; 6,101 FF; 7.5 BRAM; 7 DSP; 1 PLL |
| Complete power | 0.265 W total; 0.159 W dynamic; 0.105 W static; Low-confidence vectorless |
| Complete latency | 2.770680 ms/16-RDM accepted decision through registered voter |
| Board bitstream | Not claimed; authoritative I/O constraints are unavailable |

Version 2 corrects the public architecture boundary by adding and verifying the
manuscript-defined output voter, regenerates all FPGA results from the complete
Vivado 2025.1 design, releases the frozen accuracy package, and replaces the
earlier group-wise description with the implemented per-output-channel
quantization terminology.
