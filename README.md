# Radar Fall-Detection Accelerator

> **Release v1.0.0.** The corrected accelerator core passes XSim and internal
> post-route timing and reports 0.265 W. Board I/O constraints and a bitstream
> are explicitly outside this release scope.

This repository stages the algorithm-to-RTL artifacts for a two-stage,
continuous radar fall-detection accelerator. A centroid-displacement detector
(CDD) filters incoming radar range-Doppler maps (RDMs) and conditionally starts
the group-wise quantized Light-STNet engine.

It is the companion artifact for the manuscript *A Robust Radar
Accelerator for Continuous Fall Detection via Centroid-Guided Activation and
Group-wise Quantized Spatio-Temporal CNN*. The owner has approved public release
during the manuscript review period.

## Verified status

| Item | Status | Evidence |
|---|---|---|
| Portable CDD-to-NN regression | Pass | One CDD trigger, all Light-STNet states, signed int8 result `-6` (`0xFA`), 2.77084 ms full valid-processing interval; see [`portable_fullpath.log`](reports/rebuild/portable_fullpath.log) |
| Hardware parameter packing | Pass | Generated ROM images are byte-identical to the staged deployed images |
| Corrected Ping-Pong RAM | Functionally verified | 8-bit data, 775 words (addresses 0--774), matching the RTL address range and the earlier CNN2D IP configuration |
| Clean XSim regression of corrected source | Pass | One trigger, all states, output `0xFA`; CDD/NN/full intervals 0.465031/2.305620/2.770671 ms |
| Clean corrected-source internal timing | Pass | Setup WNS/TNS 0.000/0.000 ns; hold WHS 0.021 ns; pulse WPWS 3.000 ns; zero failing endpoints |
| Selected timing/power evidence | Pass | 0.265 W total, 0.160 W dynamic, 0.105 W static; Low-confidence vectorless estimate including 0.103 W PLL; see [`golden_vivado_2025.1`](reports/golden_vivado_2025.1/) |
| Board bitstream | Out of scope | This release is an accelerator core; top-level LOC/IOSTANDARD and external I/O-delay constraints are intentionally not claimed |

The source-audit artifacts deliberately preserve two non-golden historical
checkpoints:

- The routed checkpoint reports **0.268 W**, but setup timing fails
  (`WNS = -0.625 ns`, `TNS = -19.583 ns`, 121 failing endpoints).
- Post-route physical optimization closes the same design at
  `WNS = 0.004 ns`, `TNS = 0`, `WHS = 0.055 ns`, `THS = 0`,
  `WPWS = 3.000 ns`, and `TPWS = 0`, but reports **0.269 W**.
- Both historical checkpoints used the incorrectly migrated 32-bit x 128-word
  `PINGPONG_RAM`; neither certifies the corrected source in this directory.

The selected clean corrected-source run uses 8-bit x 775-word `PINGPONG_RAM`,
closes internal timing, and reports **0.265 W**. NSTD-1, UCIO-1, and TIMING-18
remain visible in the reports as expected accelerator-core interface notices;
their severities were not downgraded.

Accordingly, **0.268 W is not presented here as a verified golden result**.
See [`AUDIT_REPORT.md`](AUDIT_REPORT.md) for the full evidence chain.

## Architecture and input convention

One accelerator decision consumes 16 single-stream RDM frames. Each frame is
62 rows x 50 columns of unsigned 8-bit samples. The CDD uses an amplitude
threshold of 85, requires at least 100 active bins per valid frame, and triggers
when the ordered centroid displacement is strictly greater than 7 range bins.
Only a triggered window is replayed to Light-STNet.

The network channel configuration is `[[1, 4, 8, 16, 32], [32, 32, 32]]`.
The staged hardware parameters use 8-bit activations, signed 4-bit weights,
12-bit signed fused biases, and power-of-two post-layer scales represented by
3-bit right shifts. More detail is in
[`docs/architecture.md`](docs/architecture.md).

## Repository layout

- `algorithm/`: network definition, exported hardware parameters, packer, and
  independent result checker; the custom quantization implementation is not
  included.
- `fpga/`: Verilog RTL, full-path testbench, constraints, memory images, and
  relative-path Vivado Tcl scripts.
- `examples/`: the cleared 16-frame regression vector.
- `reports/source_audit/`: historical reports retained as non-golden evidence.
- `reports/rebuild/`: local regression and clean-rebuild output.
- `reports/golden_vivado_2025.1/`: publishable timing, power, utilization,
  routing, DRC/methodology, and internal-coverage reports.
- `archive/RADAR_FPGA_Vivado2018/`: curated copy of the original Vivado
  2018.3 project targeting `xc7vx485tffg1157-1`; its historical 0.302 W
  report is explicitly separate from the 0.265 W release baseline.
- `licenses/`: preserved license text from the earlier CNN2D source repository.

## Environment record

| Component | Version/status |
|---|---|
| Portable reference checks | Python 3.6.8, verified |
| Portable RTL simulation | Icarus Verilog 12.0, verified |
| FPGA implementation target | Vivado v2025.1 win64 build 6140274; clean staging rebuild completed 2026-08-03 |
| FPGA target | ZC702, `xc7z020clg484-1` |
| PyTorch / NumPy / CUDA / cuDNN | Exact historical versions not verified |

## Reproduce the verified functional regression

The tested portable flow used Python 3.6.8 and Icarus Verilog 12.0. It requires
no Python packages beyond the standard library:

```bash
IVERILOG=/path/to/iverilog VVP=/path/to/vvp \
  bash fpga/scripts/run_portable_sim.sh
```

The script regenerates the ROMs, runs the full CDD -> trigger -> Light-STNet
simulation, and checks the hashes, CDD decision, layer traversal, and final
output. Expected terminal markers include:

```text
TEST_PASS latency_aligned triggers=1 output_hex=fa state_seen=111111111
PASS: NN accumulator=-46 scale=0.125 signed_score=-6 rtl_hex=FA
```

## Rebuild in Vivado 2025.1

The following commands were used for the clean Windows Vivado rebuild and can
be rerun with `vivado` on `PATH`:

```text
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1

# Or run each stage separately:
vivado -mode batch -source fpga/scripts/create_project.tcl
vivado -mode batch -source fpga/scripts/run_vivado_simulation.tcl
vivado -mode batch -source fpga/scripts/run_implementation.tcl
```

Use a new location by setting `RADAR_BUILD_DIR`. The project script creates the
ZC702 project and all required IPs, including the PLL, from repository data.
The implementation script exits nonzero for timing violations, uncovered
internal timing endpoints, unexpected DRC/methodology errors or critical
warnings, or a post-route-phys-opt total on-chip power value other than the
selected 0.265 W. NSTD-1, UCIO-1, and the 19 expected TIMING-18 interface
findings are recorded as accelerator-core scope notices rather than hidden.

The intended configuration is Vivado 2025.1 build 6140274,
`xc7z020clg484-1`, board part `xilinx.com:zc702:part0:1.4`, top `CNN_top`, and a
100 MHz PLL input/output clock. A board bitstream is intentionally not claimed:
the accelerator-core interface still needs verified ZC702 pin, I/O-standard,
and interface-delay constraints.

## Power boundary

The historical 0.268 W number is a Vivado post-route **estimated total on-chip
power**, not a board measurement and not workload-averaged energy. Its report
uses vectorless/default activity (no VCD/SAIF), has Low confidence, and includes
the PLL. Conditions are typical process, 25 C ambient, 250 LFM airflow, no heat
sink, medium board, and the report's default device rail voltages. It consists
of 0.162 W dynamic and 0.106 W device-static power.

The selected corrected-source implementation reports 0.265 W total on-chip power
(0.160 W dynamic and 0.105 W device static) under the same general vectorless
reporting boundary. It includes a 0.103 W PLL contribution. The earlier 0.268 W
result remains historical evidence from a timing-failing, incorrectly migrated
RAM configuration and is not substituted for the clean result.

The manuscript's 0.302 W value is a separate conservative comparison value. It
must not be substituted for, averaged with, or described as the same analysis
as the clean Vivado rerun.

## Algorithm and data limitations

The exported parameters and the staged sample are sufficient for the verified
hardware regression. The original dataset, matching training checkpoint, and
an exact historical Python/PyTorch/CUDA environment lock were not found in a
publishable, verifiable form. The custom quantization/QAT implementation is
intentionally excluded, and this repository does not claim full training
reproduction. See [`algorithm/README.md`](algorithm/README.md).

## Licensing and citation

The repository is released under the [`MIT License`](LICENSE). Most CNN2D RTL
files match the earlier MIT-licensed source; its original notice is preserved
in [`licenses/CNN2D-MIT.txt`](licenses/CNN2D-MIT.txt). The custom quantization
implementation is not part of the public repository. See
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

Citation metadata is in [`CITATION.cff`](CITATION.cff). Project contact: GitHub
user [`@zuoupup`](https://github.com/zuoupup).
