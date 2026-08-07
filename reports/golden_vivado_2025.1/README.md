# Vivado 2025.1 Gold Reports

All three designs were generated with Vivado 2025.1 SW build 6140274, IP build
6138677, `xc7z020clg484-1`, a 100-MHz PLL boundary, and default vectorless
power propagation without VCD/SAIF. Power confidence is Low.

| Directory | RTL boundary | Total/dynamic/static power | Timing |
|---|---|---:|---:|
| `complete_voting/` | CDD + CNN + registered 3-of-5 voter | 0.265/0.159/0.105 W | WNS +0.034 ns; WHS +0.048 ns |
| `cdd_only/` | PLL + CDD only | 0.213/0.107/0.106 W | WNS +0.434 ns; WHS +0.128 ns |
| `cnn_only/` | PLL + CNN only | 0.269/0.163/0.106 W | WNS +0.210 ns; WHS +0.057 ns |

The complete directory also contains `VOTER_NETLIST_PRESENCE.rpt` and
`VOTER_UTILIZATION.rpt`, proving that the routed voter drives both final output
ports and occupies 4 LUTs/9 FFs.

Only `.rpt`, tool-version text, and repository-relative standalone source-file
inventories are published. Host and local absolute paths were redacted;
numeric report content was not changed. Each directory's
`REPORT_PROVENANCE.sha256` records the raw-local and public-copy hashes. The
CNN-only inventory explicitly contains no `bdd.v`, `frame_ctrl.v`,
`pixel_ctrl.v`, or `output_voter.v`. DCP, SDF, generated netlists, bitstreams,
and caches are excluded.

`complete_voting/SOURCE_MANIFEST.sha256` locks the repository RTL, constraints,
memories, testbenches, vectors, and Tcl/reference scripts that reproduce the
complete design. Regenerate it with
`python docs/generate_vivado_source_manifest.py`.

These reports sign off the accelerator-core boundary. NSTD-1/UCIO-1 and
TIMING-18 remain because authoritative board pins/I/O delays are not claimed.
