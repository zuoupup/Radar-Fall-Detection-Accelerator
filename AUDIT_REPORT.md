# Publication Audit Report

Audit date: 2026-08-03 (Asia/Shanghai)
Source root inspected read-only: local Radar source tree
Independent staging directory: sibling release-staging tree

## Executive decision

**The local accelerator-core release candidate is accepted for preparation.**
A clean Vivado 2025.1 rebuild of the corrected source passes full-path XSim and
internal setup/hold/pulse-width timing and reports 0.265 W. On 2026-08-03, the
user accepted 0.265 W and explicitly excluded board pin, I/O-standard, external
interface-delay constraints, and bitstream generation from the release scope.
NSTD-1, UCIO-1, and TIMING-18 remain visible as scope notices; their severities
have not been downgraded.

The user subsequently confirmed the repository name
`Radar-Fall-Detection-Accelerator`, public visibility, the MIT license, the
annotated `v1.0.0` tag, public redistribution of the regression vector, and
acceptance of manuscript-review exposure. The custom quantization
implementation remains excluded.

No file in the original source tree was deleted, overwritten, or renamed. All
release work was performed in the independent staging directory.

The source root is not a Git repository. An older CNN2D Git worktree found in
local recoverable storage was consulted only for provenance and its MIT notice;
its remote/history was not modified. All release work was therefore performed
in the independent sibling staging tree.

## Candidate project identity

The audited Vivado project is `fpga_design/ZC702_RADAR/ZC702_RADAR.xpr`:

| Property | Audited value |
|---|---|
| Tool | Vivado v2025.1 (win64), build 6140274 |
| Device | `xc7z020clg484-1` |
| Board part | `xilinx.com:zc702:part0:1.4` |
| Synthesis top | `CNN_top` |
| Simulation top | `tb_fullpath_latency_aligned` |
| Main generated clock | 100 MHz |
| Clock IP | `clk_wiz_0`, PLL primitive, 100 MHz input and output |
| Required memory IP | `Weight_Rom`, `BN_Rom`, `PINGPONG_RAM`, `CONV1D_RAM` |
| Synthesis strategy | `Flow_PerfOptimized_high`, rebuilt hierarchy, retiming enabled |
| Implementation strategy | `Performance_NetDelay_high`, with `AggressiveExplore` pre- and post-route physical optimization |

Key source-root-relative evidence locations were:

| Evidence | Source-relative location | Embedded report time |
|---|---|---|
| Project definition | `fpga_design/ZC702_RADAR/ZC702_RADAR.xpr` | N/A |
| Migrated Ping-Pong IP configuration | `fpga_design/ZC702_RADAR/ZC702_RADAR.srcs/sources_1/ip/PINGPONG_RAM/PINGPONG_RAM.xci` | N/A |
| 0.268 W route power | `fpga_design/ZC702_RADAR/ZC702_RADAR.runs/impl_pll_retime_1/CNN_top_power_routed.rpt` | 2026-08-03 11:34:49 |
| Failing route timing | `fpga_design/ZC702_RADAR/ZC702_RADAR.runs/impl_pll_retime_1/CNN_top_timing_summary_routed.rpt` | 2026-08-03 11:34:47 |
| 0.269 W post-route-phys-opt power | `fpga_design/ZC702_RADAR/PLL_reports/retime_experiment/CNN_top_pll_retime_power.rpt` | 2026-08-03 11:36:55 |
| Passing post-route-phys-opt timing | `fpga_design/ZC702_RADAR/PLL_reports/retime_experiment/CNN_top_pll_retime_timing.rpt` | 2026-08-03 11:36:53 |
| Clean corrected-source reports | staging `reports/rebuild/vivado_2025.1/` | 2026-08-03 17:18--17:19 |
| Clean XSim event trace | staging `reports/rebuild/vivado_fullpath_events.csv` | 2026-08-03 17:09:26 |

The source project is not a deployable ZC702 board design as audited. Its XDC
contains no top-level pin, I/O-standard, or interface-delay constraints. The DRC
report contains NSTD-1 and UCIO-1 Critical Warnings for all 20 logical ports,
and methodology reports TIMING-18 for 19 data/reset I/O ports. No successful
bitstream evidence was found or claimed. This is now an explicit release-scope
boundary rather than an accelerator-core functional or internal-timing failure.

## Timing and power evidence

| Checkpoint/report pair | Setup | Hold | Pulse width | Power | Disposition |
|---|---:|---:|---:|---:|---|
| Clean corrected-source post-route phys-opt | WNS 0.000 ns; TNS 0; 0/17530 failing | WHS 0.021 ns; THS 0; 0 failing | WPWS 3.000 ns; TPWS 0; 0 failing | 0.265 W | Selected accelerator-core release evidence |
| Route | WNS -0.625 ns; TNS -19.583 ns; 121/17549 failing | WHS 0.055 ns; THS 0; 0 failing | WPWS 3.000 ns; TPWS 0; 0 failing | 0.268 W | Reject: setup fails |
| Post-route phys-opt | WNS 0.004 ns; TNS 0; 0/17549 failing | WHS 0.055 ns; THS 0; 0 failing | WPWS 3.000 ns; TPWS 0; 0 failing | 0.269 W | Reject as golden: incorrect RAM IP and incomplete I/O constraints |

For the clean corrected-source run, `check_timing` reports zero `no_clock`,
zero `constant_clock`, and zero `unconstrained_internal_endpoints` objects.
Route status reports 12,087/12,087 routable nets fully routed and zero routing
errors. This does not cure the missing top-level input/output delays identified
by TIMING-18.

The clean implementation uses 6,471 LUTs, 6,092 flip-flops, two RAMB36 plus
eleven RAMB18 primitives (7.5 BRAM tiles), seven DSP48E1 blocks, and one PLL.
Its vectorless/default-activity power estimate is 0.265 W: 0.160 W dynamic and
0.105 W device static. The component table assigns 0.103 W to the PLL and
0.010 W to block RAM. The report remains Low confidence and uses no VCD/SAIF.

The clean report hashes are:

```text
CNN_top_timing_summary_postroute_physopt.rpt
  ab0eaf0fa8ac7ec61b2bb8928466f9e783325e8c0817a7cff15b1434d0e2b4cc
CNN_top_power_postroute_physopt.rpt
  573e46bb8f3dd30f0c41ae2982b6144f1196e7716c46d667e70a417964f0483e
CNN_top_utilization_postroute_physopt.rpt
  828def65a80dd5b763494dc49b51f8ea829c4d240d258323489d571937695a16
CNN_top_check_timing_internal.rpt
  67273f8eff028d9c3570daebc66797b82b4078a0182b03e82c561014ea22ef54
```

The raw local evidence is byte-locked by these SHA-256 values. Publishable
copies are stored under `reports/golden_vivado_2025.1/`; the local host and
absolute report-output path in their headers are redacted, and line endings
and trailing whitespace are normalized. Numeric report content is unchanged.
The raw-to-published hash mapping is retained in `REPORT_PROVENANCE.sha256`.

```text
route_0p268_power_timing_failed.rpt
  0b87d557216b86db4f4164d60204e95ae7abde0bb41072b1f42618a9c81338e1
route_0p268_timing_failed.rpt
  66a6be51dae724bc25baa7ebb3838d1c027f260935656f0ff35c7ed7bef452ee
postroute_physopt_0p269_power_timing_met.rpt
  0df3d8e17fb4cdd98d76cc4f88e3e70052775f2f9b454213a2eca46f0fa40dd1
postroute_physopt_0p269_timing_met.rpt
  476f8b0f4cdf283122f10597180519f656f3ca4b6d589ad6c3740280e298c241
postroute_physopt_0p269_utilization.rpt
  9334816b11571fa0bab87886a02be14aae02c6c32f68e4813b3a0b7b11f2ce4a
route_drc.rpt
  0f3f287a5f48cf8c166192f295a261190652111356e33d94283dba9170e25c20
route_methodology.rpt
  2690ab6acacecfb78c9f69bab6379b2a979649d984e0fd2c83693aee5e51229b
```

### Historical 0.268 W boundary

The route report identifies a routed `CNN_top` on `xc7z020clg484-1` and gives:

- Total on-chip power: 0.268 W
- Dynamic: 0.162 W
- Device static: 0.106 W
- PLL contribution: 0.103 W
- Clock / logic / signals / block RAM / DSP: 0.032 / 0.004 / 0.007 /
  0.013 / 0.002 W
- Process: typical; production device models
- Ambient: 25 C; junction: 28.1 C; airflow: 250 LFM; heat sink: none;
  medium 10 x 10 inch board; effective theta-JA: 11.5 C/W
- Clock: 100 MHz
- Simulation activity file: none
- Activity confidence: I/O Low, internal Medium; overall Low

It is therefore a vectorless/default-activity Vivado post-route estimate, not a
board measurement, test-vector power result, or duty-cycle average.

### Power-number separation

- `0.268 W`: an actual historical route report, but not selected because that
  checkpoint fails setup and uses the incorrect migrated RAM configuration.
- `0.265 W`: the user-accepted clean corrected-source, timing-clean Vivado
  2025.1 accelerator-core release result. It is reported exactly as generated.
- `0.269 W`: timing-clean post-route-phys-opt result for that same incorrect IP
  configuration; also non-golden.
- `0.302 W`: a separate conservative value retained for manuscript comparison;
  it is not the result of the current Vivado rerun.
- `2.68 W`: corrected decimal-point transcription error; it must not be used.

## Source/IP correspondence failure

The staged RTL connects each of eight `PINGPONG_RAM` instances with an 8-bit
data port and a 10-bit address. Layer 0 writes and reads 775 samples per bank,
using addresses 0 through 774. The earlier CNN2D IP configuration is 8-bit x
775 words.

The audited `ZC702_RADAR` project instead configures this IP as 32-bit x 128
words. The paired synthesis log emits 24 `Synth 8-689` warnings: every one of
the eight instances connects a 10-bit address to a 7-bit port and 8-bit data to
32-bit input/output ports. Vivado consequently pads/truncates data and prunes
address bits. A portable regression using that 32 x 128 configuration
reproduces the incorrect output `0x33`; using 8 x 775 restores the
algorithm-reference output `0xFA`. The release project generator has therefore
been corrected to 8 x 775. The clean XSim run returns `0xFA`, and the clean
implementation contains none of the 24 `Synth 8-689` RAM width/address mismatch
warnings. The retained RTL does emit six `Synth 8-324` warnings when Vivado
unrolls the original runtime max-pool clear bound beyond its implemented 25
entries; an attempted semantic cleanup changed placement and was rejected, so
the release keeps the original RTL behavior.

## Algorithm-to-RTL functional chain

The staged regression vector contains 49,600 unsigned samples (16 x 62 x 50)
and has
SHA-256:

```text
d283f7fcdc4ff0ecaa3c5f945655b1025a1bb225dd7e59c632021e409fd5db0b
```

The independent checker confirms:

- CDD thresholds: amplitude >= 85, at least 100 bins per valid frame,
  displacement > 7 bins, with min frame index 7 before max frame index 14.
- Reference displacement: 7.056888942 bins; trigger asserted.
- Exactly one RTL trigger.
- Light-STNet states LAYER0 through LAYER7 observed, including 2-D, 1-D,
  Ping-Pong RAM writes, and FC-valid activity.
- Final quantized accumulator -46, scale 0.125, signed output -6 / `0xFA`;
  exported floating reference -0.375.
- RTL output `0xFA`.
- Portable-model CDD/NN/full intervals of 0.465040/2.305780/2.770840 ms.
- Clean Vivado XSim CDD/NN/full intervals of
  0.465031/2.305620/2.770671 ms, with the same single trigger, all-state
  coverage, and `0xFA` result.

The COE SHA-256 values are:

```text
weights_all.coe  99dd90204b9c90d21c02113a6f428d19cce06f5f0f7a33b95bdd749bb1cc2d40
BN_all.coe       09b6674e681af57770d39260dae676c3a09cd1bf2f24fded911d78b864ea959b
```

This functional regression is independent of the historical Vivado power
estimate. No claim is made that the 0.268 W report used its activity.

## Reproducibility limits

- The clean corrected-source flow was executed with Windows Vivado v2025.1
  build 6140274 in a new timestamped build directory. It passed XSim and
  internal timing. The gate script now treats the explicitly accepted
  NSTD-1/UCIO-1/TIMING-18 interface findings as accelerator-core scope notices
  and uses 0.265 W as the release target.
- The exact historical Python/PyTorch/CUDA/cuDNN package set was not recoverable.
- A checkpoint matching the staged exported parameters was not identified for
  public release; the available QAT checkpoint differs in final-layer parameters.
- The original training/evaluation dataset is not included.
- The custom quantization implementation and QAT orchestration script are
  intentionally excluded from the public manifest; redistribution clearance
  for the staged synthetic/regression vector still requires owner confirmation.

## Staging hygiene

The candidate public file set passes the local secret-pattern and machine-path
scans, contains no file larger than 10 MB, and has no Python cache, checkpoint,
bitstream, DCP, or waveform database. Raw historical Vivado reports are retained
locally for audit but ignored from the public set because they contain host/path
metadata. The original dataset, checkpoints, run caches, failed intermediate
event traces, and unrelated experiment testbenches are excluded.

Line endings are controlled by `.gitattributes`; the input vector and COE files
are exempted from text conversion because their verified SHA-256 values cover
the exact CRLF bytes. `docs/release_manifest.sha256` covers the candidate public
files other than itself and locally ignored audit/build outputs.

## Required publication gate

Before any GitHub write, require all of the following from the same clean
corrected-source implementation. The status of the 2026-08-03 rebuild is shown
in parentheses:

1. Full-path XSim regression output `0xFA` and exactly one CDD trigger (pass).
2. Routed setup, hold, and pulse-width checks with zero failing endpoints
   (pass at report precision, with setup WNS 0.000 ns).
3. No uncovered internal timing endpoints (pass); top-level board I/O timing is
   explicitly out of scope.
4. No DRC/methodology Error or Critical Warning other than the documented
   accelerator-core NSTD-1/UCIO-1 scope notices (pass under accepted scope).
5. A power report from that routed checkpoint, with all activity and environment
   settings recorded and a total of 0.265 W (pass; accepted by the user).
6. A complete source/report manifest generated after the clean rebuild.
7. Ownership/redistribution clearance for the staged regression vector and an
   explicit decision on review/double-blind exposure (confirmed). The custom
   quantization implementation is excluded.

All publication choices and release-scope confirmations required for remote
operation were received on 2026-08-03.
