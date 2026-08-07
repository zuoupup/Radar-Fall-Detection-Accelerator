# Vivado 2025.1 Implementation Reports

These sanitized reports were generated with Vivado 2025.1 build 6140274 for
`xc7z020clg484-1` at 100 MHz.

| Directory | Boundary | Power (total/dynamic/static) | Timing |
|---|---|---:|---|
| `complete_voting/` | Complete accepted path | 0.265/0.159/0.105 W | WNS +0.034 ns; WHS +0.048 ns; WPWS 3.000 ns |
| `cdd_only/` | CDD-only | 0.213/0.107/0.106 W | WNS +0.434 ns; WHS +0.128 ns |
| `cnn_only/` | CNN-only | 0.269/0.163/0.106 W | WNS +0.210 ns; WHS +0.057 ns |

The complete implementation uses 6,460 LUTs, 6,101 FFs, 7.5 BRAM tiles,
seven DSPs, 13 I/Os, and one PLL. All reported setup, hold, and pulse-width
checks have zero failing endpoints. Internal no-clock, constant-clock, and
unconstrained-endpoint counts are zero.

The power reports use no simulation activity file and record Low confidence.
Each independently runnable boundary includes its own PLL and device-static
term, so standalone totals are not additive.

The accelerator-core interface lacks authoritative board LOC, IOSTANDARD, and
external I/O-delay constraints. NSTD-1, UCIO-1, and TIMING-18 remain visible,
and no bitstream is claimed.
