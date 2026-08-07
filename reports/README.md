# Reports

- `golden_vivado_2025.1/complete_voting/`: complete-path timing, utilization,
  route, DRC/methodology, power, and final-output connectivity reports. The
  directory name is retained for script compatibility; the reports are the
  complete implementation basis.
- `golden_vivado_2025.1/cdd_only/`: independently runnable CDD-only reports.
- `golden_vivado_2025.1/cnn_only/`: independently runnable CNN-only reports.
- `rebuild/`: portable and XSim event traces used by the numeric ledger.
- `manuscript_basis/`: evidence decisions, calculation ledger, and
  machine-readable ground truth.

Published Vivado reports have host/path metadata removed. Raw-to-public hashes
are recorded in the corresponding `REPORT_PROVENANCE.sha256` files. Current
DCP/SDF/netlists, caches, waveforms, and bitstreams are not published.
