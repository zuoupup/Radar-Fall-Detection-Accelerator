# Frozen Accuracy Evaluation

This directory is the frozen evaluation package used for the revised
manuscript. It implements a valid-output-stream sliding 3-of-5 vote: a score
strictly greater than 0.5 is a raw fall decision, the first four decisions are
passed through unchanged, and every later result is the majority of the newest
five valid decisions. The test list is evaluated globally in its stored order.

Run the dependency-free audit from the repository root:

```bash
python algorithm/evaluation/verify_frozen_metrics.py
```

It verifies the test-list and checkpoint SHA-256 values, recomputes every raw
decision and vote from the five released prediction CSVs, and checks all
confusion matrices. Expected voted accuracies are 99.135447% for FP32 epoch197,
99.783862% for both A8/W8 and A8/W4 per-channel checkpoints, and 99.855908% for
both A8/W8 and A8/W4 per-tensor ablations.

## Recreating predictions

The five small checkpoints and the exact source used to reconstruct the FP32
and fake-quantized networks are included. With the radar dataset placed so the
relative entries in `test_manifest/test2.txt` resolve, install the recorded
CPU evaluation environment and run, for example:

```bash
python -m pip install -r algorithm/evaluation/requirements-evaluation.txt

python algorithm/evaluation/reproduce_fp_predictions.py \
  --code-root algorithm/evaluation/source \
  --test-list algorithm/evaluation/test_manifest/test2.txt \
  --weights algorithm/evaluation/checkpoints/fp32_epoch197.pth \
  --output-csv algorithm/evaluation/predictions/fp_epoch197_predictions.csv

python algorithm/evaluation/reproduce_qat_predictions.py \
  --code-root algorithm/evaluation/source \
  --test-list algorithm/evaluation/test_manifest/test2.txt \
  --weights algorithm/evaluation/checkpoints/a8w4_per_channel.pth \
  --weight-bits 4 --per-channel true \
  --output-csv algorithm/evaluation/predictions/qat_pc_w4_predictions.csv
```

The released prediction CSVs were regenerated with CPython 3.14.4,
PyTorch 2.12.1+cpu, and NumPy 2.4.6. The dataset itself is not redistributed;
therefore checkpoint-to-prediction replay requires the user-supplied dataset,
while prediction-to-metric verification is fully self-contained.

`FROZEN_ARTIFACTS.sha256` locks the checkpoints, test list, prediction CSVs,
and principal evaluation scripts. Verify it from the repository root with
`sha256sum -c algorithm/evaluation/FROZEN_ARTIFACTS.sha256` on a compatible
shell.

The list is lexicographically ordered and contains source-sequence boundaries;
the reported value is consequently called **test-list-stream voted accuracy**,
not continuous-sequence event accuracy. Per-channel means one weight scale per
output channel. Per-tensor is a separate ablation, not the deployed mode.
