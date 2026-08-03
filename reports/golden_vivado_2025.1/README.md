# Vivado 2025.1 Accelerator-Core Reports

These reports come from the clean corrected-source post-route physical-
optimization run completed on 2026-08-03 with Vivado v2025.1 build 6140274,
`xc7z020clg484-1`, and the generated 100 MHz PLL.

Verified results:

- setup WNS/TNS: 0.000/0.000 ns, zero failing endpoints;
- hold WHS/THS: 0.021/0.000 ns, zero failing endpoints;
- pulse-width WPWS/TPWS: 3.000/0.000 ns, zero failing endpoints;
- internal no-clock, constant-clock, and unconstrained-endpoint counts: zero;
- total on-chip power: 0.265 W (0.160 W dynamic, 0.105 W device static);
- utilization: 6,471 LUTs, 6,092 FFs, 7.5 BRAM tiles, seven DSPs, and one PLL.

The target is explicitly an accelerator core, not a ready-to-program ZC702
board wrapper. Accordingly, the unmodified DRC/methodology content records
NSTD-1, UCIO-1, and TIMING-18 for the unconstrained external interface. These
scope notices do not alter the internal timing result, and no bitstream is
claimed.

For publication hygiene, the report header's local host and absolute output
path were redacted, and line endings/trailing whitespace were normalized.
Numeric report content was not edited.
`REPORT_PROVENANCE.sha256` maps each raw local report hash to its published
redacted copy. Regenerate these copies with:

```bash
python3 docs/sanitize_vivado_reports.py
```
