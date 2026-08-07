#!/usr/bin/env python3
"""Verify the released predictions and the manuscript voting metrics."""

import csv
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TEST_LIST = ROOT / "test_manifest" / "test2.txt"

CONFIGURATIONS = {
    "FP32 epoch197": (
        "fp_epoch197_predictions.csv",
        "fp32_epoch197.pth",
        "25b18b94662a68f7f90c222722700663b3062ce853f9729a66374be6c7b58fc7",
        (348, 1028, 10, 2),
    ),
    "A8/W8 per-channel": (
        "qat_pc_w8_predictions.csv",
        "a8w8_per_channel.pth",
        "b55057e7edc945b9d6db47e3ef5a82d97a4a5cdb0ec5ae1548c678604db97f85",
        (348, 1037, 1, 2),
    ),
    "A8/W4 per-channel": (
        "qat_pc_w4_predictions.csv",
        "a8w4_per_channel.pth",
        "b3a15b13e155055fa7be1d6b872fd5ce58f396b016802d3ef2ab718ae74ab8b5",
        (348, 1037, 1, 2),
    ),
    "A8/W8 per-tensor": (
        "qat_pt_w8_predictions.csv",
        "a8w8_per_tensor.pth",
        "805e67124113bbe60bfb010487cd0147c61f06809e8dea2e7c6c4841ac5db814",
        (348, 1038, 0, 2),
    ),
    "A8/W4 per-tensor": (
        "qat_pt_w4_predictions.csv",
        "a8w4_per_tensor.pth",
        "eeecc120ddbc679107025131a33158a83487c7e99c337729b5ce89338d92782b",
        (348, 1038, 0, 2),
    ),
}

TEST_LIST_SHA256 = "6dc9e5f26b5a71a72b98ff3ddcf093c6b26c25178bbee499d71f0268bf56dad0"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def vote_global_raw_warmup(raw, window=5, threshold=3):
    voted = []
    for index, value in enumerate(raw):
        if index + 1 < window:
            voted.append(value)
        else:
            voted.append(int(sum(raw[index - window + 1 : index + 1]) >= threshold))
    return voted


def confusion(predictions, labels):
    tp = sum(p == 1 and y == 1 for p, y in zip(predictions, labels))
    tn = sum(p == 0 and y == 0 for p, y in zip(predictions, labels))
    fp = sum(p == 1 and y == 0 for p, y in zip(predictions, labels))
    fn = sum(p == 0 and y == 1 for p, y in zip(predictions, labels))
    return tp, tn, fp, fn


def safe_div(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def load_test_manifest():
    entries = []
    with TEST_LIST.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            fields = line.strip().split()
            if len(fields) != 2:
                raise AssertionError("invalid test-list row {}".format(line_number))
            entries.append((fields[0], int(fields[1])))
    return entries


def verify_configuration(name, prediction_name, checkpoint_name, checkpoint_hash, expected, manifest):
    checkpoint = ROOT / "checkpoints" / checkpoint_name
    actual_hash = sha256(checkpoint)
    if actual_hash != checkpoint_hash:
        raise AssertionError("{} checkpoint SHA-256 mismatch".format(name))

    csv_path = ROOT / "predictions" / prediction_name
    with csv_path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != len(manifest):
        raise AssertionError("{} row count {} != {}".format(name, len(rows), len(manifest)))

    labels = []
    raw = []
    stored_vote = []
    for index, (row, (path, label)) in enumerate(zip(rows, manifest)):
        if int(row["index"]) != index or row["path"] != path or int(row["label"]) != label:
            raise AssertionError("{} manifest mismatch at row {}".format(name, index))
        probability = float(row["probability"])
        computed_raw = int(probability > 0.5)
        if int(row["raw"]) != computed_raw:
            raise AssertionError("{} raw threshold mismatch at row {}".format(name, index))
        labels.append(label)
        raw.append(computed_raw)
        stored_vote.append(int(row["vote_global"]))

    voted = vote_global_raw_warmup(raw)
    if voted != stored_vote:
        raise AssertionError("{} stored vote differs from recomputation".format(name))

    actual = confusion(voted, labels)
    if actual != expected:
        raise AssertionError("{} confusion {} != {}".format(name, actual, expected))
    tp, tn, fp, fn = actual
    accuracy = safe_div(tp + tn, len(labels))
    precision = safe_div(tp, tp + fp)
    recall = safe_div(tp, tp + fn)
    specificity = safe_div(tn, tn + fp)
    f1 = safe_div(2 * precision * recall, precision + recall)
    print(
        "PASS {:22s} accuracy={:.6f}% precision={:.6f}% recall={:.6f}% "
        "specificity={:.6f}% f1={:.6f}% TP/TN/FP/FN={}/{}/{}/{}".format(
            name,
            100 * accuracy,
            100 * precision,
            100 * recall,
            100 * specificity,
            100 * f1,
            tp,
            tn,
            fp,
            fn,
        )
    )


def main():
    if sha256(TEST_LIST) != TEST_LIST_SHA256:
        raise AssertionError("test-list SHA-256 mismatch")
    manifest = load_test_manifest()
    if len(manifest) != 1388:
        raise AssertionError("expected 1388 test-list entries")
    for name, values in CONFIGURATIONS.items():
        verify_configuration(name, *values, manifest)
    print("ALL_FROZEN_VOTING_METRICS_PASS configurations=5 samples_each=1388")


if __name__ == "__main__":
    main()
