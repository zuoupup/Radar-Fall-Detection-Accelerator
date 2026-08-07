# Algorithm Artifacts

This directory contains both the deployed hardware parameter export and the
frozen manuscript-accuracy evaluation package.

## Dependency-free hardware checks

```bash
python algorithm/scripts/pack_hardware_parameters.py
python algorithm/scripts/verify_fullpath_reference.py \
  --events reports/rebuild/vivado_fullpath_events.csv
```

The packer validates every W4 weight, 12-bit fused bias, and power-of-two scale,
reconstructs the 122-word weight ROM and 157-word bias/scale ROM, and checks the
published hashes. The full-path verifier independently recomputes the CDD
trigger and signed final score, then checks the raw and registered voter events.

## Frozen accuracy package

[`evaluation/`](evaluation/) includes:

- five selected FP32/fake-quantized checkpoints;
- the exact 1,388-entry test-list manifest;
- frozen prediction CSVs;
- FP32 and QAT prediction-reconstruction scripts;
- the custom fake-quantization source needed to load the checkpoints;
- a standard-library-only metric and artifact-hash verifier.

Run:

```bash
python algorithm/evaluation/verify_frozen_metrics.py
```

The deployed checkpoint is A8/W4 with per-output-channel weight scaling and
achieves 99.783862% under the global 3-of-5 test-list-stream vote. Per-tensor
A8/W8 and A8/W4 are published as ablations, not as the deployed quantizer.

Checkpoint-to-prediction replay requires the radar dataset, which is not
redistributed. Prediction-to-metric reproduction is self-contained. Exact
commands and the recorded Python/PyTorch/NumPy environment are in
[`evaluation/README.md`](evaluation/README.md).

## Source inventory

- `src/network/Network9.py`: compact Light-STNet definition used by parameter export.
- `evaluation/source/`: frozen evaluation model and fake-quantization reconstruction.
- `exported_params/`: parameters that reproduce the deployed ROM images.
- `configs/hardware_config.json`: machine-readable hardware numeric contract.
- `scripts/voting_reference.py`: bit-accurate voter reference/vector generator.
- `scripts/export_reference.py`: parameter-export reference.

The frozen test list is lexicographically ordered and is not a reconstructed
wall-clock stream; published accuracy is therefore named test-list-stream
voted accuracy. Continuous event-level claims use separate real-sequence
evidence described in the paper.
