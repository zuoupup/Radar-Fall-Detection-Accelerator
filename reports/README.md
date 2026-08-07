# Reports

- `golden_vivado_2025.1/complete_voting/`: complete CDD + CNN + registered voter
  timing, utilization, route, DRC/methodology, power, and voter-netlist reports.
- `golden_vivado_2025.1/cdd_only/`: independent PLL + CDD implementation reports.
- `golden_vivado_2025.1/cnn_only/`: independent PLL + CNN implementation reports.
- `manuscript_basis/`: requirement/audit reports, power boundary, accuracy audit,
  single numeric ground truth, calculation ledger, and regeneration script.
- `rebuild/`: committed functional event traces; new local Vivado run products
  are ignored.

Published `.rpt` files retain all numeric content but redact the local host and
absolute report/checkpoint paths. Standalone source inventories are converted
to repository-relative paths. Each stage's `REPORT_PROVENANCE.sha256` maps the
raw local SHA-256 to the public redacted SHA-256.

DCP, SDF, generated timing netlists, bitstreams, caches, and waveforms are not
published. The manuscript timing basis is routed STA plus passing behavioral
XSim; it does not claim full-CNN SDF simulation.
