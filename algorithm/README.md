# Algorithm Artifacts

This directory contains the Light-STNet definition, exported hardware
parameters, and deterministic reference checks for the RTL implementation.

## Hardware-parameter checks

From the repository root:

```bash
python3 algorithm/scripts/pack_hardware_parameters.py
python3 algorithm/scripts/verify_fullpath_reference.py \
  --events reports/rebuild/portable_fullpath_events.csv
```

The packer validates every W4 weight, 12-bit bias, and power-of-two shift,
reconstructs the exact 122-word weight ROM and 157-word bias/scale ROM, and
checks their SHA-256 values. The verifier independently recomputes the CDD
decision and signed quantized score before comparing the RTL event log.

## Quantization boundary

The deployed implementation uses per-output-channel weight scaling. There are
eight quantized layers and 157 output-channel/bias entries. Each physical bias
record is a fixed 15-bit value containing a 3-bit scale code and a 12-bit signed
bias. A native per-tensor representation would need 1,908 bias-plus-scale bits;
the per-channel representation needs 2,355 bits. Both map to the same fixed
157 × 15-bit memory and scaling datapath in the common engine, so no additional
LUT, FF, BRAM, DSP, or arithmetic unit is introduced between those modes.

## Source inventory

- `src/network/Network9.py`: Light-STNet/RDTNet network definition.
- `scripts/export_reference.py`: parameter-export reference.
- `scripts/pack_hardware_parameters.py`: ROM packing and hash checks.
- `scripts/verify_fullpath_reference.py`: independent complete-path checker.
- `exported_params/`: deployed parameter files.
- `configs/hardware_config.json`: machine-readable hardware contract.

## Training and evaluation scope

The manuscript reports 99.71% floating-point accuracy and 99.43% deployed
A8/W4 per-channel accuracy. Those values and their original evaluation protocol
are unchanged by the FPGA rebuild.

The radar dataset, local training products, and checkpoints are not
redistributed. The public scripts and exported parameters support the
algorithm-to-RTL checks; the repository does not claim a complete retraining
environment.
