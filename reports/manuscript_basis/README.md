# Manuscript Implementation Basis

This directory records the evidence and exact arithmetic used to update FPGA
implementation values in the revised manuscript.

| Question | Primary file |
|---|---|
| Complete Vivado 2025.1 rebuild and sign-off | `VIVADO2025_COMPLETE_REBUILD_REPORT.md` |
| Selected power/energy boundary | `POWER_ENERGY_BASIS.md` |
| Runnable-boundary definitions | `POWER_ENERGY_BOUNDARY_DEFINITION.md` |
| Exact arithmetic and display rounding | `CALCULATION_LEDGER.md` |
| Human-readable implementation values | `NUMERIC_GROUND_TRUTH.md` |
| Machine-readable implementation values | `numeric_ground_truth.json` |
| Power-report fields and hashes | `POWER_REPORT_EVIDENCE.md` |
| Quantization terminology and metadata | `ACCURACY_QUANTIZATION_AUDIT.md` |

Regenerate the derived files with:

```bash
python reports/manuscript_basis/build_numeric_ledger.py
```

The FPGA rebuild updates implementation metrics only. It does not replace the
manuscript's 99.71% floating-point or 99.43% deployed A8/W4 per-channel
accuracy results.
