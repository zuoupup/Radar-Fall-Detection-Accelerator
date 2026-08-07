# Radar Fall-Detection Accelerator

This repository accompanies *A Robust Radar Accelerator for Continuous Fall
Detection via Centroid-Guided Activation and Per-Channel Quantized
Spatio-Temporal CNN*. It contains the CDD front end, Light-STNet accelerator,
reproducible Vivado project flow, testbenches, and implementation evidence.

The revised FPGA results come from one clean Vivado 2025.1 implementation for
the ZC702 (`xc7z020clg484-1`) at 100 MHz. The historical Vivado 2018.3/Virtex-7
project is retained under
[`archive/RADAR_FPGA_Vivado2018/`](archive/RADAR_FPGA_Vivado2018/) only for
traceability and is not a source of revised-manuscript data.

## Verified implementation result

| Item | Result |
|---|---:|
| Tool / target | Vivado 2025.1 build 6140274 / ZC702 / `xc7z020clg484-1` |
| Clock | 100 MHz, with a 100-MHz input-to-output PLL |
| Resources | 6,460 LUT; 6,101 FF; 7.5 BRAM tiles; 7 DSP; 1 PLL |
| Routed timing | WNS +0.034 ns; WHS +0.048 ns; WPWS 3.000 ns; zero failing endpoints |
| Complete-path latency | 2.770680 ms per accepted 16-RDM decision |
| Complete-path power | 0.265 W total = 0.159 W dynamic + 0.105 W device static |
| Complete-path energy | 45.89 uJ/RDM |
| Path-weighted average | 23.14 uJ/RDM at `p = 3439/8055` |
| Model accuracy | 99.71% floating point; 99.43% deployed A8/W4 per-channel |

The accuracy values are the unchanged manuscript evaluation results; the FPGA
rebuild changes implementation metrics, not the network evaluation protocol.
The power result is a Vivado post-route vectorless estimate with no VCD/SAIF
and **Low** confidence. It is total on-chip power, not a board measurement.

Board LOC/IOSTANDARD and external I/O-delay constraints are unavailable. The
reports therefore retain NSTD-1, UCIO-1, and TIMING-18, and this
accelerator-core release does not claim a ready-to-download bitstream.

## Processing boundaries

The standalone designs remove the other algorithmic stage from the source file
set. Each keeps its own PLL and reset synchronizer so that it is independently
runnable with the same external clock boundary.

| Boundary | Included logic | Power (total/dynamic/static) | Latency | Energy |
|---|---|---:|---:|---:|
| CDD-only | PLL + CDD | 0.213/0.107/0.106 W | 0.465030 ms | 6.19 uJ/RDM |
| CNN-only | PLL + Light-STNet | 0.269/0.163/0.106 W | 2.305620 ms | 38.76 uJ/RDM |
| Complete accepted path | PLL + CDD + Light-STNet + final decision logic | 0.265/0.159/0.105 W | 2.770680 ms | 45.89 uJ/RDM |

Standalone totals are not additive because that would duplicate PLL and device
static power. The workload value uses CDD-only energy for rejected windows and
complete-path energy for accepted windows:

```text
[4616 × 99.05139 + 3439 × 734.23020] / (8055 × 16)
= 23.13966 uJ/RDM ≈ 23.14 uJ/RDM
```

See the [boundary definition](reports/manuscript_basis/POWER_ENERGY_BOUNDARY_DEFINITION.md)
and [calculation ledger](reports/manuscript_basis/CALCULATION_LEDGER.md).

## Quick checks

The dependency-free numeric audit reparses the released reports and event
files, checks the implementation metrics, and regenerates the calculation
ledger:

```bash
python reports/manuscript_basis/build_numeric_ledger.py
```

The portable RTL regression additionally requires Icarus Verilog:

```bash
IVERILOG=/path/to/iverilog VVP=/path/to/vvp \
  bash fpga/scripts/run_portable_sim.sh
```

## Vivado 2025.1 reproduction

With Vivado 2025.1 build 6140274 on the Windows `PATH`, run from a fresh clone:

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1
```

The script creates a new project, regenerates the Xilinx IP, runs unit and
complete-path simulation, performs synthesis and routed implementation,
exports the reports, and applies the release gates. Stage-by-stage commands and
the independent CDD/CNN builds are documented in
[`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).

## Repository map

- `algorithm/`: network definition, exported parameters, and evaluation aids.
- `fpga/`: synthesizable RTL, testbenches, constraints, memories, and Tcl flow.
- `examples/`: complete-path regression inputs and reference vectors.
- `reports/golden_vivado_2025.1/`: sanitized complete and standalone reports.
- `reports/manuscript_basis/`: implementation audits and numeric ledgers.
- `archive/RADAR_FPGA_Vivado2018/`: historical Virtex-7 project, excluded from
  revised results.

Current 2025.1 DCP/SDF/netlists, Vivado caches, waveforms, bitstreams, and the
radar dataset are intentionally excluded. The repository is MIT licensed; the
original CNN2D MIT notice is preserved in
[`licenses/CNN2D-MIT.txt`](licenses/CNN2D-MIT.txt), and citation metadata is in
[`CITATION.cff`](CITATION.cff).
