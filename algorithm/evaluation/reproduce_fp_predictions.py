#!/usr/bin/env python3
"""Reproduce raw and 5-of-3 sliding-vote accuracy from a frozen model/test list."""

import argparse
import csv
import os
import re
import sys
import types

import torch


def install_torchsummary_stub():
    module = types.ModuleType("torchsummary")
    module.summary = lambda *args, **kwargs: None
    sys.modules.setdefault("torchsummary", module)


def vote_global(raw_predictions, window_size=5, threshold=3):
    voted = []
    for index, value in enumerate(raw_predictions):
        if index + 1 < window_size:
            voted.append(value)
        else:
            voted.append(int(sum(raw_predictions[index - window_size + 1:index + 1]) >= threshold))
    return voted


def sequence_key(path):
    name = os.path.basename(path)
    match = re.match(r"(.+_data\d+)_([0-9]+)_\d+\.npy$", name)
    return match.group(1) if match else name


def frame_number(path):
    name = os.path.basename(path)
    match = re.match(r".+_data\d+_([0-9]+)_\d+\.npy$", name)
    return int(match.group(1)) if match else -1


def vote_reset_per_sequence(raw_predictions, paths, window_size=5, threshold=3):
    voted = []
    history = []
    prior_key = None
    for value, path in zip(raw_predictions, paths):
        key = sequence_key(path)
        if key != prior_key:
            history = []
            prior_key = key
        history.append(value)
        if len(history) > window_size:
            history.pop(0)
        voted.append(value if len(history) < window_size else int(sum(history) >= threshold))
    return voted


def metrics(name, predictions, labels):
    correct = sum(int(prediction == label) for prediction, label in zip(predictions, labels))
    total = len(labels)
    class_rows = []
    for label in (0, 1):
        indices = [index for index, actual in enumerate(labels) if actual == label]
        class_correct = sum(int(predictions[index] == label) for index in indices)
        class_rows.append((label, class_correct, len(indices)))
    print("{} correct={}/{} accuracy={:.6f}%".format(name, correct, total, 100.0 * correct / total))
    for label, class_correct, class_total in class_rows:
        print("{} class={} correct={}/{} accuracy={:.6f}%".format(
            name, label, class_correct, class_total, 100.0 * class_correct / class_total
        ))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code-root", required=True)
    parser.add_argument("--test-list", required=True)
    parser.add_argument("--weights", required=True)
    parser.add_argument("--output-csv", required=True)
    parser.add_argument("--batch-size", type=int, default=128)
    args = parser.parse_args()

    code_root = os.path.abspath(args.code_root)
    sys.path.insert(0, code_root)
    install_torchsummary_stub()
    from Dataset_reader import Fall_Dataset
    from network.Network9 import RDTNet

    torch.manual_seed(11)
    torch.set_num_threads(max(1, min(8, os.cpu_count() or 1)))
    model = RDTNet([[1, 4, 8, 16, 32], [32, 32, 32]])
    state = torch.load(args.weights, map_location="cpu", weights_only=True)
    model.load_state_dict(state)
    model.eval()

    dataset = Fall_Dataset(args.test_list)
    loader = torch.utils.data.DataLoader(
        dataset, batch_size=args.batch_size, shuffle=False, drop_last=False
    )
    probabilities = []
    labels = []
    paths = []
    with torch.no_grad():
        for inputs, batch_labels, batch_paths in loader:
            batch_size = inputs.shape[0]
            inputs = inputs.reshape(batch_size * 16, 1, 62, 50).float()
            output = model(inputs).reshape(-1)
            probabilities.extend(float(value) for value in output)
            labels.extend(int(value) for value in batch_labels.reshape(-1))
            paths.extend(batch_paths)

    raw = [int(value > 0.5) for value in probabilities]
    voted_global = vote_global(raw)
    voted_per_sequence = vote_reset_per_sequence(raw, paths)
    metrics("RAW", raw, labels)
    metrics("VOTE_GLOBAL_RAW_WARMUP", voted_global, labels)
    metrics("VOTE_RESET_PER_SEQUENCE_RAW_WARMUP", voted_per_sequence, labels)

    sequence_changes = sum(
        sequence_key(paths[index]) != sequence_key(paths[index - 1])
        for index in range(1, len(paths))
    )
    label_changes = sum(labels[index] != labels[index - 1] for index in range(1, len(labels)))
    nonmonotonic = 0
    for index in range(1, len(paths)):
        if sequence_key(paths[index]) == sequence_key(paths[index - 1]):
            if frame_number(paths[index]) < frame_number(paths[index - 1]):
                nonmonotonic += 1
    print("ORDER sequence_changes={} label_changes={} within_sequence_numeric_regressions={}".format(
        sequence_changes, label_changes, nonmonotonic
    ))

    os.makedirs(os.path.dirname(os.path.abspath(args.output_csv)), exist_ok=True)
    with open(args.output_csv, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["index", "path", "label", "probability", "raw", "vote_global", "vote_reset_per_sequence"])
        for index, row in enumerate(zip(paths, labels, probabilities, raw, voted_global, voted_per_sequence)):
            writer.writerow((index,) + row)


if __name__ == "__main__":
    main()
