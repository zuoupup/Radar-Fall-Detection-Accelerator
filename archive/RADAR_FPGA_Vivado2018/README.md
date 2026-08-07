# Original Vivado 2018.3 project archive

This directory is a curated archival copy of the earlier desktop project:

```text
C:\Users\10549\Desktop\RADAR_FPGA_Vivado2018\CNN2D
```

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
and must not replace or be averaged with the repository's selected corrected
Vivado 2025.1 cascaded baseline of **0.265 W**.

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

Key SHA-256 values:

```text
86a8a7c1b22a0db30d287353ebc5be287ca4cef32ee44d6d4312ad5809bdaecd  CNN2D/CNN2D.xpr
3aec4a1a3d8237bcb8289f81fb87dc095cf68959541b8520f65d8dee974b3770  CNN2D/CNN2D.runs/impl_1/CNN_top_power_routed.rpt
b3477c5e9eaddd64574fc7e725387388074808a28309f2309a6fbe096050b967  CNN2D/CNN2D.runs/impl_1/CNN_top_timing_summary_routed.rpt
f6f8dcf7c48c511c35eda26e48bc73a854d886e5cebf6bb5f5c1d6aa98661b1c  CNN2D/CNN2D.runs/impl_1/CNN_top_routed.dcp
```
