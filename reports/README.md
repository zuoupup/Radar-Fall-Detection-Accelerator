# Reports

- `source_audit/` contains local historical reports copied without editing.
  They are evidence for the publication audit, not golden release results, and
  are ignored for publication because they retain host/path metadata.
- `rebuild/portable_fullpath.*` contains the passing portable functional
  regression.
- `rebuild/vivado_2025.1/` contains the 2026-08-03 clean corrected-source
  implementation reports. The raw local copies remain ignored because their
  headers contain host/path metadata.
- `golden_vivado_2025.1/` contains publishable copies of the selected 0.265 W,
  timing-clean accelerator-core reports and a raw-to-published hash mapping.
