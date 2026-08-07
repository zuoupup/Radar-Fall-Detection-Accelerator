#!/usr/bin/env python3
"""Reconstruct a saved fake-quant model and audit its voting accuracy."""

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


def sequence_key(path):
    name = os.path.basename(path)
    match = re.match(r"(.+_data\d+)_([0-9]+)_\d+\.npy$", name)
    return match.group(1) if match else name


def vote(raw, paths=None):
    voted = []
    history = []
    prior_key = None
    for index, value in enumerate(raw):
        if paths is not None:
            key = sequence_key(paths[index])
            if key != prior_key:
                history = []
                prior_key = key
        history.append(value)
        if len(history) > 5:
            history.pop(0)
        voted.append(value if len(history) < 5 else int(sum(history) >= 3))
    return voted


def report(name, predictions, labels):
    correct = sum(int(prediction == label) for prediction, label in zip(predictions, labels))
    print("{} correct={}/{} accuracy={:.6f}%".format(
        name, correct, len(labels), 100.0 * correct / len(labels)
    ))
    for label in (0, 1):
        indices = [index for index, actual in enumerate(labels) if actual == label]
        class_correct = sum(int(predictions[index] == label) for index in indices)
        print("{} class={} correct={}/{} accuracy={:.6f}%".format(
            name, label, class_correct, len(indices), 100.0 * class_correct / len(indices)
        ))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code-root", required=True)
    parser.add_argument("--test-list", required=True)
    parser.add_argument("--weights", required=True)
    parser.add_argument("--weight-bits", type=int, choices=(4, 8), required=True)
    parser.add_argument("--per-channel", choices=("true", "false"), required=True)
    parser.add_argument("--output-csv", required=True)
    args = parser.parse_args()

    code_root = os.path.abspath(args.code_root)
    sys.path.insert(0, code_root)
    install_torchsummary_stub()
    import qat_vote as source

    per_channel = args.per_channel == "true"

    def quant_config(name, module):
        config = source.GlobalConfig()
        config.x_quant_bits = 8
        config.y_quant_bits = 8
        config.w_quant_bits = args.weight_bits
        config.symmetry = False
        config.power_of_2 = True
        config.act = source.Scale.Fixed
        config.weight = source.Scale.Fixed
        config.per_channel = per_channel
        return config

    torch.manual_seed(11)
    torch.set_num_threads(max(1, min(8, os.cpu_count() or 1)))
    device = torch.device("cpu")
    floating_model = source.RDTNet(source.channel_list).to(device).eval()
    fused_model = source.quantize_fx.fuse_fx(floating_model).to(device)
    quantized_model = source.prepare_for_qconfig(fused_model, quant_config).to(device)
    state = torch.load(args.weights, map_location="cpu", weights_only=True)
    current_state = quantized_model.state_dict()
    resized_buffers = []
    for key, value in state.items():
        if key in current_state and current_state[key].shape != value.shape:
            parent_name, buffer_name = key.rsplit(".", 1)
            parent = quantized_model.get_submodule(parent_name)
            if buffer_name not in parent._buffers:
                raise RuntimeError("unexpected checkpoint shape mismatch for non-buffer {}: {} != {}".format(
                    key, tuple(value.shape), tuple(current_state[key].shape)
                ))
            parent._buffers[buffer_name] = torch.empty_like(value)
            resized_buffers.append((key, tuple(current_state[key].shape), tuple(value.shape)))
    quantized_model.load_state_dict(state)
    print("RESIZED_CHECKPOINT_BUFFERS={}".format(len(resized_buffers)))
    source.enable_fixed_quantization(quantized_model)
    quantized_model.eval()

    dataset = source.Fall_Dataset(args.test_list)
    loader = torch.utils.data.DataLoader(dataset, batch_size=128, shuffle=False, drop_last=False)
    probabilities = []
    labels = []
    paths = []
    with torch.no_grad():
        for inputs, batch_labels, batch_paths in loader:
            batch_size = inputs.shape[0]
            inputs = inputs.reshape(batch_size * 16, 1, 62, 50).float().to(device)
            output = quantized_model(inputs).reshape(-1)
            probabilities.extend(float(value) for value in output)
            labels.extend(int(value) for value in batch_labels.reshape(-1))
            paths.extend(batch_paths)

    raw = [int(value > 0.5) for value in probabilities]
    global_vote = vote(raw)
    sequence_vote = vote(raw, paths)
    report("RAW", raw, labels)
    report("VOTE_GLOBAL_RAW_WARMUP", global_vote, labels)
    report("VOTE_RESET_PER_SEQUENCE_RAW_WARMUP", sequence_vote, labels)

    os.makedirs(os.path.dirname(os.path.abspath(args.output_csv)), exist_ok=True)
    with open(args.output_csv, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["index", "path", "label", "probability", "raw", "vote_global", "vote_reset_per_sequence"])
        for index, row in enumerate(zip(paths, labels, probabilities, raw, global_vote, sequence_vote)):
            writer.writerow((index,) + row)


if __name__ == "__main__":
    main()
