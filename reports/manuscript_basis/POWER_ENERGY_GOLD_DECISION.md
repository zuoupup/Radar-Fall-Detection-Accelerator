# Power and Energy Gold Decision

## Decision

The manuscript gold basis is the complete voting-inclusive Vivado 2025.1
ZC702 implementation: **0.265 W total**, **0.159 W dynamic**, **0.105 W device
static**, **2.770680 ms/window**, and **45.89 uJ/RDM**.  The sequence-specific
analytical workload average is **23.14 uJ/RDM** at `p=3439/8055`.

For transparent stage reporting, CDD-only is **0.213 W / 465.030 us / 6.19
uJ/RDM**, while CNN-only is **0.269 W / 2.305620 ms / 38.76 uJ/RDM**.  These
standalone totals include their own PLL/static terms and are not additive.

## Rejected interpretations

- `0.11 W` is not the total power of the standalone CDD design and must not be
  used for total energy.  The new report gives 0.107 W dynamic and 0.106 W
  static, totaling 0.213 W.
- `u_bdd = 0.004 W` is a hierarchy dynamic estimate, not board or standalone
  CDD power.
- `E_full - E_CDD` is an accepted-path incremental energy, not CNN-only energy.
- No power number is a board measurement or workload-averaged continuous-trace
  measurement; all are Low-confidence vectorless Vivado estimates.
- The historical Vivado 2018.3 Virtex-7 project is archival evidence only.

At 10% NN activation the analytical value is **10.16 uJ/RDM**, so it does not
fall below 9.8 uJ/RDM.  The arithmetic crossover is **9.09%**, subject to the
different input/processing boundaries of the compared prior work.
