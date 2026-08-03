# Algorithm Artifacts

This directory contains the Light-STNet network definition, hardware-exported
parameters, and deterministic scripts used to validate the RTL parameter
images and final output.

## Verified, dependency-free path

From the repository root:

```bash
python3 algorithm/scripts/pack_hardware_parameters.py
python3 algorithm/scripts/verify_fullpath_reference.py \
  --events reports/rebuild/portable_fullpath_events.csv
```

The packer validates every W4 weight, 12-bit bias, and power-of-two shift,
reconstructs the exact 122-word weight ROM and 157-word bias/scale ROM, then
checks their SHA-256 values. The verifier independently recomputes the CDD
decision and final quantized score before comparing the RTL event log.

## Source inventory

- `src/network/Network9.py`: Light-STNet/RDTNet network definition.
- `scripts/export_reference.py`: parameter-export reference, now accepting
  checkpoint, test-list, sample-index, and output-directory arguments.
- `exported_params/`: the parameters that reproduce the deployed ROM images.
- `configs/hardware_config.json`: machine-readable hardware numeric contract.

## Full training/export command status

The custom quantization implementation and its QAT orchestration script are
intentionally excluded from this public release. In addition, the original
list files, dataset, matching pretrained/QAT checkpoint, and exact
Python/PyTorch/CUDA environment were not available as a verified
redistributable set. The available local QAT checkpoint does not match the
staged exported final-layer parameters and is intentionally excluded.

For that reason, no `requirements.txt` with guessed versions is provided, and
the repository does not claim that training or checkpoint-to-export reproduction
has been verified. `export_reference.py` is retained as a numeric export
reference, not as a claim that the excluded QAT flow is reproducible.
