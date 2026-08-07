# Original Vivado 2018.3 project archive

This directory is a curated archival copy of the earlier desktop project
`RADAR_FPGA_Vivado2018/CNN2D`.

It is **the original Vivado 2018.3 project targeting
`xc7vx485tffg1157-1`**.  Open
[`CNN2D/CNN2D.xpr`](CNN2D/CNN2D.xpr) with Vivado 2018.3.  The synthesis top
is `CNN_top`, the simulation top is `tb_CNN2D`, and the routed clock
constraint is 100 MHz.

## Archived implementation evidence

The retained 2018.3 routed reports identify `CNN_top` on
`xc7vx485tffg1157-1` and record:

- setup WNS: +0.668 ns
- hold WHS: +0.064 ns
- total on-chip power: **0.302 W**
- dynamic power: 0.058 W
- device-static power: 0.243 W

The 0.302 W value is a Low-confidence, vectorless Vivado estimate with no
VCD/SAIF activity file.  It is historical evidence, not a board measurement,
and must not replace or be averaged with the repository's voting-complete
Vivado 2025.1/ZC702 gold result of **0.265 W**.

Primary evidence:

- `CNN2D/CNN2D.runs/impl_1/CNN_top_power_routed.rpt`
- `CNN2D/CNN2D.runs/impl_1/CNN_top_timing_summary_routed.rpt`
- `CNN2D/CNN2D.runs/impl_1/CNN_top_routed.dcp`

## Provenance and scope

The desktop directory contained a nested Git working tree whose recorded
origin was `git@github.com:ljj05170930/CNN2D` at commit
`4f9a975a0adc84b82551dc053af84dd1e6439052`.  It was not clean when archived:
the current RTL/testbench edits and the untracked CDD/BDD integration sources
were deliberately included as found on 2026-08-07.  No commit, reset, remote
change, or cleanup was performed in that desktop working tree.

The archive retains the XPR, RTL, testbenches, XDC, XCI files, COE/MIF files,
reference data, PythonDV utilities, synthesis products, implementation reports,
interactive report files, and checkpoints.  The nested `.git`, local
`.venv`, Vivado caches, generated IP HDL, and simulator work directories were
excluded because they are machine-local or reproducible and would expand the
archive from about 303 MB to little benefit.

For safe public redistribution, the XPR's single original desktop `Path`
attribute was changed to the equivalent relocatable `$PPRDIR/CNN2D.xpr`.
No source, device, constraint, IP setting, report, or checkpoint content was
changed.

Key SHA-256 values:

```text
acbf6095095a91df78b1c14d3a232b03a95cc3856a8ecc0e7a9946becc7e9cc2  CNN2D/CNN2D.xpr
3aec4a1a3d8237bcb8289f81fb87dc095cf68959541b8520f65d8dee974b3770  CNN2D/CNN2D.runs/impl_1/CNN_top_power_routed.rpt
b3477c5e9eaddd64574fc7e725387388074808a28309f2309a6fbe096050b967  CNN2D/CNN2D.runs/impl_1/CNN_top_timing_summary_routed.rpt
f6f8dcf7c48c511c35eda26e48bc73a854d886e5cebf6bb5f5c1d6aa98661b1c  CNN2D/CNN2D.runs/impl_1/CNN_top_routed.dcp
```
