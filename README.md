# Radar Fall-Detection Accelerator

This is the voting-complete artifact for *A Robust Radar Accelerator for
Continuous Fall Detection via Centroid-Guided Activation and Per-Channel
Quantized Spatio-Temporal CNN*. The current gold design is a clean Vivado
2025.1 implementation for the ZC702 (`xc7z020clg484-1`) at 100 MHz. It includes
the CDD front end, Light-STNet, and the registered sliding 3-of-5 output voter
described in the revised manuscript.

The historical Vivado 2018.3/Virtex-7 project is retained under
[`archive/RADAR_FPGA_Vivado2018/`](archive/RADAR_FPGA_Vivado2018/) only for
traceability. It is not the source of any revised-manuscript FPGA result.

## Gold result

| Item | Voting-complete result |
|---|---:|
| Tool / target | Vivado 2025.1 build 6140274 / ZC702 / `xc7z020clg484-1` |
| Clock | 100 MHz, 100-MHz input-to-output PLL |
| Resources | 6,460 LUT; 6,101 FF; 7.5 BRAM tiles; 7 DSP; 1 PLL |
| Routed timing | WNS +0.034 ns; WHS +0.048 ns; WPWS +3.000 ns; zero failing endpoints |
| Full-path latency | 2.770680 ms per 16-RDM decision, including the voter update |
| Full-path power | 0.265 W total = 0.159 W dynamic + 0.105 W device static |
| Full-path total energy | 45.89 uJ/RDM |
| Workload average | 23.14 uJ/RDM at `p=3439/8055` |
| Deployed accuracy | 99.78% test-list-stream voted accuracy, A8/W4 per-channel |

The power result is a Vivado post-route, default-vectorless estimate with no
VCD/SAIF and **Low** confidence. It is total on-chip power, not board-measured
power. Board LOC/IOSTANDARD and external I/O-delay constraints are not
available; NSTD-1, UCIO-1, and TIMING-18 are retained in the reports, and this
accelerator-core release does not claim a bitstream.

## Voting contract

Each valid signed 8-bit NN score produces a raw fall bit (`score > 0`). Only
valid NN outputs update the history. The first four valid decisions pass
through raw; from the fifth onward, `fall_alarm` is asserted when at least
three of the newest five decisions are fall. Invalid gaps and CDD-rejected
windows do not advance the voter. Reset clears its history and output.

The voter is instantiated as `CNN_top/u_output_voter`, survives routed
implementation as 4 LUTs and 9 FFs, and drives both final top-level outputs.
The public unit test matches 4,363/4,363 deterministic and randomized cycles.

## Independently implemented stage boundaries

The standalone designs remove the other algorithmic stages; they do not merely
disable them. Each retains its own PLL and reset synchronizer so it remains an
independently runnable design with the same 100-MHz clock-management boundary.

| Boundary | Included logic | Power (total/dynamic/static) | Latency | Total energy |
|---|---|---:|---:|---:|
| CDD-only | PLL + CDD; no CNN/voter | 0.213/0.107/0.106 W | 465.030 us | 6.19 uJ/RDM |
| CNN-only | PLL + CNN; no CDD/voter | 0.269/0.163/0.106 W | 2.305620 ms | 38.76 uJ/RDM |
| Full accepted | PLL + CDD + CNN + voter | 0.265/0.159/0.105 W | 2.770680 ms | 45.89 uJ/RDM |

Standalone totals are not additive because adding them would duplicate PLL and
static power. The hierarchy value `u_bdd = 0.004 W` is not standalone CDD
power. See the [boundary definition](reports/manuscript_basis/POWER_ENERGY_BOUNDARY_DEFINITION.md)
and [calculation ledger](reports/manuscript_basis/CALCULATION_LEDGER.md).

## Quick self-contained checks

The voting vector generator and frozen metric audit use only the Python
standard library:

```bash
python algorithm/scripts/voting_reference.py \
  --output examples/voting/voting_vectors.txt \
  --seed 260807 --random-cycles 4096
python algorithm/evaluation/verify_frozen_metrics.py
python reports/manuscript_basis/build_numeric_ledger.py
```

The last command reparses the released Vivado reports and XSim event files,
checks the expected resource/timing/voter values, and regenerates the numeric
ground truth and calculation ledger.

## Vivado 2025.1 reproduction

With Vivado 2025.1 build 6140274 on the Windows `PATH`, run from a fresh clone:

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1
```

That command creates a new project, regenerates the Xilinx IP, runs the voter
unit test and full-path XSim regression, performs clean synthesis and routed
implementation, exports the reports, and audits the voter in the routed
netlist. The equivalent stage-by-stage commands and standalone CDD/CNN flows
are in [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).

Expected functional markers include:

```text
TEST_PASS output_voter vectors=4363
TEST_PASS voting_fullpath triggers=1 raw_score=-6 raw_hex=fa alarm=0 state_seen=111111111
IMPLEMENTATION_PASS
VOTER_NETLIST_AUDIT_PASS
```

## Accuracy package

[`algorithm/evaluation/`](algorithm/evaluation/) contains the frozen FP32,
per-channel A8/W8 and A8/W4, and per-tensor A8/W8 and A8/W4 checkpoints; the
exact 1,388-entry test-list manifest; prediction CSVs; source reconstruction;
and independent metric verification. The deployed mode uses per-output-channel
weight quantization. The per-tensor rows are ablations.

The radar dataset is not redistributed. Consequently, the released CSVs make
prediction-to-metric verification self-contained, while checkpoint-to-prediction
replay requires the user to supply the dataset at the relative paths in the
manifest. The list is lexicographically ordered, so the paper reports
**test-list-stream voted accuracy**, not continuous-sequence event accuracy.

## Repository map

- `algorithm/evaluation/`: checkpoints, manifest, predictions, evaluation code.
- `algorithm/exported_params/`: deployed quantized parameters.
- `fpga/rtl/`: synthesizable CDD, CNN, voter, and standalone tops.
- `fpga/tb/`: voter, complete-path, and stage latency testbenches.
- `fpga/scripts/`: clean project, simulation, implementation, and audit flows.
- `examples/`: complete-path input and voter golden vectors.
- `reports/golden_vivado_2025.1/`: host/path-redacted complete and standalone reports.
- `reports/manuscript_basis/`: architecture audits and the single numeric ledger.
- `archive/RADAR_FPGA_Vivado2018/`: original Vivado 2018.3 project targeting
  `xc7vx485tffg1157-1`, preserved only as historical evidence.

Raw-to-public report hashes are recorded in each report directory's
`REPORT_PROVENANCE.sha256`. Current 2025.1 DCP/SDF/netlists, Vivado caches,
waveforms, bitstreams, and the dataset are intentionally excluded. The labeled
2018.3 archive alone retains its historical routed DCP as provenance evidence.

## License and citation

The repository is MIT licensed. The original CNN2D MIT notice is preserved in
[`licenses/CNN2D-MIT.txt`](licenses/CNN2D-MIT.txt). Citation metadata is in
[`CITATION.cff`](CITATION.cff).
