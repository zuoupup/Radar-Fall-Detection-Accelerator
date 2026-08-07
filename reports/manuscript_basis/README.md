# Revised-Manuscript Evidence Map

| Manuscript claim | Evidence |
|---|---|
| Sliding 3-of-5 voter definition | `VOTING_REQUIREMENT_TRACE.md` |
| Old public implementation lacked the voter | `VOTING_IMPLEMENTATION_AUDIT.md` |
| 4,363-cycle RTL/reference agreement | `VOTING_RTL_VERIFICATION_REPORT.md` |
| Per-channel quantizer and frozen accuracies | `ACCURACY_QUANTIZATION_AUDIT.md` |
| Complete 2025.1 clean rebuild and voter netlist | `VIVADO2025_COMPLETE_REBUILD_REPORT.md` |
| Comparable CDD/CNN/full power reports | `POWER_REPORT_EVIDENCE.md` |
| PLL/static/latency/idle boundary | `POWER_ENERGY_BOUNDARY_DEFINITION.md` |
| Accepted and rejected power interpretations | `POWER_ENERGY_GOLD_DECISION.md` |
| Every manuscript-facing FPGA/accuracy number | `NUMERIC_GROUND_TRUTH.md` |
| Unrounded formulas and display precision | `CALCULATION_LEDGER.md`, `calculation_ledger.csv` |

Run `python reports/manuscript_basis/build_numeric_ledger.py` at the repository
root to parse the public Vivado reports, event traces, and prediction CSVs and
regenerate the numeric artifacts. The script rejects unexpected power,
latency, resource, timing, voter, or accuracy inputs.
