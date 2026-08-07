# Power Report Evidence

All three entries were generated from independent clean implemented designs
for `xc7z020clg484-1` at 100 MHz with Vivado 2025.1 build 6140274.  They use
the same vectorless/default activity methodology and no VCD/SAIF interval.

| Boundary | Total | Dynamic | Static | Clocks | Logic | Signals | BRAM | DSP | I/O | Activity file | Confidence | Report | SHA-256 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CDD-only | 0.213 | 0.107 | 0.106 | 0.002 | <0.001 | <0.001 | 0.000 | 0.001 | <0.001 | --- | Low | reports/golden_vivado_2025.1/cdd_only/cdd_only_top_power_vectorless_postroute_physopt.rpt | 726e229a12ea707be0d9bf0245726b73fcf3ef67d2a6b954cfd4ac555c696b61 |
| CNN-only | 0.269 | 0.163 | 0.106 | 0.035 | 0.005 | 0.010 | 0.010 | 0.000 | <0.001 | --- | Low | reports/golden_vivado_2025.1/cnn_only/cnn_only_top_power_vectorless_postroute_physopt.rpt | 5bef0612887019323abf82904c26fb333ad4998bf95a2e1bb82fc6bcf4003366 |
| Full accepted + voter | 0.265 | 0.159 | 0.105 | 0.033 | 0.004 | 0.007 | 0.010 | 0.002 | <0.001 | --- | Low | reports/golden_vivado_2025.1/complete_voting/CNN_top_power_postroute_physopt.rpt | 16a080fdf5c29f065ef8093b43dcd0aeab0c7b28e3752f40932720dd6cb1ebd1 |

Component entries retain the exact report strings; `<0.001` is not silently
converted to zero.  Hierarchical dynamic values relevant to interpretation are:

- CDD-only: `u_bdd = 0.004 W`, `u_clk_wiz_0 = 0.104 W`.
- CNN-only: `u_CNN2D = 0.059 W`, `u_clk_wiz_0 = 0.104 W`.
- Full: `u_bdd = 0.004 W`, `u_CNN2D = 0.051 W`, `u_clk_wiz_0 = 0.104 W`.

The totals are estimated on-chip powers, not board measurements.  The Low
confidence rating is material and is repeated in the manuscript/repository.
