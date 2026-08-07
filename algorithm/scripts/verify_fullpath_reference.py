#!/usr/bin/env python3
"""Verify the public full-path vector, CDD decision, and quantized NN output."""

import argparse
import csv
import hashlib
import math
from pathlib import Path


EXPECTED_INPUT_SHA256 = "d283f7fcdc4ff0ecaa3c5f945655b1025a1bb225dd7e59c632021e409fd5db0b"
EXPECTED_WEIGHT_ROM_SHA256 = "99dd90204b9c90d21c02113a6f428d19cce06f5f0f7a33b95bdd749bb1cc2d40"
EXPECTED_BN_ROM_SHA256 = "09b6674e681af57770d39260dae676c3a09cd1bf2f24fded911d78b864ea959b"


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def numbers(path, convert=float):
    return [convert(token) for token in path.read_text(encoding="utf-8").split()]


def integral_numbers(path):
    values = numbers(path)
    result = [int(round(value)) for value in values]
    if any(abs(value - rounded) > 1.0e-6 for value, rounded in zip(values, result)):
        raise SystemExit("non-integral exported value in {}".format(path))
    return result


def verify_cdd(samples):
    if len(samples) != 16 * 62 * 50:
        raise SystemExit("expected 49,600 samples, found {}".format(len(samples)))
    frame_stats = []
    for frame_index in range(16):
        frame = samples[frame_index * 3100 : (frame_index + 1) * 3100]
        active = [(index // 50) for index, value in enumerate(frame) if value >= 85]
        count = len(active)
        accumulator = sum(active)
        frame_stats.append((frame_index, count, accumulator))

    valid = [item for item in frame_stats if item[1] >= 100]
    if len(valid) != 16:
        raise SystemExit("CDD reference expected 16 valid frames, found {}".format(len(valid)))
    minimum = min(valid, key=lambda item: float(item[2]) / item[1])
    maximum = max(valid, key=lambda item: float(item[2]) / item[1])
    difference_numerator = maximum[2] * minimum[1] - minimum[2] * maximum[1]
    threshold_numerator = 7 * maximum[1] * minimum[1]
    triggered = minimum[0] < maximum[0] and difference_numerator > threshold_numerator
    if not triggered:
        raise SystemExit("CDD reference did not trigger")
    return frame_stats, minimum, maximum


def verify_nn_reference(parameters):
    values = integral_numbers(parameters / "layer_6_fc2_input.txt")
    weights = integral_numbers(parameters / "layer_7_weight.txt")
    bias = integral_numbers(parameters / "layer_7_bias.txt")
    scale = numbers(parameters / "layer_7_scale_parameters.txt")
    if len(values) != 32 or len(weights) != 32 or len(bias) != 1 or len(scale) != 1:
        raise SystemExit("unexpected final-layer export dimensions")
    accumulator = sum(value * weight for value, weight in zip(values, weights)) + bias[0]
    centered_quantized_score = int(math.floor(accumulator * scale[0]))
    expected_byte = centered_quantized_score & 0xFF
    if accumulator != -46 or abs(scale[0] - 0.125) > 1.0e-9:
        raise SystemExit(
            "unexpected final-layer reference: accumulator={} scale={}".format(
                accumulator, scale[0]
            )
        )
    if centered_quantized_score != -6 or expected_byte != 0xFA:
        raise SystemExit("final quantized reference is not signed -6 / 8'hFA")
    exported_float = numbers(parameters / "layer_7_last_output.txt")
    if len(exported_float) != 1 or abs(exported_float[0] - (-0.375)) > 1.0e-9:
        raise SystemExit("unexpected exported floating-point reference")
    return accumulator, scale[0], centered_quantized_score, exported_float[0]


def verify_events(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    triggers = [row for row in rows if row["event"] == "CDD_TRIGGER"]
    outputs = [row for row in rows if row["event"] == "CNN_OUTPUT"]
    votes = [row for row in rows if row["event"] == "VOTE_OUTPUT"]
    passes = [row for row in rows if row["event"] == "TEST_PASS"]
    states = {row["top_state"] for row in rows if row["event"] == "STATE"}
    expected_states = {"{:09b}".format(1 << index) for index in range(1, 9)}
    if len(triggers) != 1 or len(outputs) != 1 or len(votes) != 1 or len(passes) != 1:
        raise SystemExit(
            "event regression counts are trigger/raw/vote/pass={}/{}/{}/{}".format(
                len(triggers), len(outputs), len(votes), len(passes)
            )
        )
    if int(outputs[0]["nn_score"]) != -6:
        raise SystemExit("RTL raw signed NN score is not -6 / 8'hFA")
    if int(votes[0]["fall_alarm"]) != 0:
        raise SystemExit("RTL voter did not classify signed -6 as non-fall")
    if not expected_states.issubset(states):
        raise SystemExit("not all Light-STNet states were observed")
    return (
        triggers[0]["time_ps"],
        outputs[0]["time_ps"],
        votes[0]["time_ps"],
    )


def main():
    parser = argparse.ArgumentParser()
    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parents[1]
    parser.add_argument(
        "--events",
        type=Path,
        default=repo_root / "reports" / "rebuild" / "vivado_fullpath_events.csv",
    )
    args = parser.parse_args()
    sample_path = repo_root / "examples" / "sample_input" / "full_path_16x62x50_u8.txt"
    parameters = repo_root / "algorithm" / "exported_params"
    weight_rom = repo_root / "fpga" / "mem" / "weights_all.coe"
    bn_rom = repo_root / "fpga" / "mem" / "BN_all.coe"

    hashes = (
        (sample_path, EXPECTED_INPUT_SHA256),
        (weight_rom, EXPECTED_WEIGHT_ROM_SHA256),
        (bn_rom, EXPECTED_BN_ROM_SHA256),
    )
    for path, expected in hashes:
        actual = digest(path)
        if actual != expected:
            raise SystemExit("SHA-256 mismatch for {}: {}".format(path, actual))

    samples = integral_numbers(sample_path)
    _, minimum, maximum = verify_cdd(samples)
    accumulator, scale, quantized, floating = verify_nn_reference(parameters)
    trigger_time, raw_output_time, vote_output_time = verify_events(args.events)

    min_centroid = float(minimum[2]) / minimum[1]
    max_centroid = float(maximum[2]) / maximum[1]
    print("PASS: input_sha256={}".format(EXPECTED_INPUT_SHA256))
    print(
        "PASS: CDD min_frame={} max_frame={} displacement={:.9f} bins trigger_time_ps={}".format(
            minimum[0], maximum[0], max_centroid - min_centroid, trigger_time
        )
    )
    print(
        "PASS: NN accumulator={} scale={} signed_score={} rtl_hex=FA float_reference={} raw_output_time_ps={}".format(
            accumulator, scale, quantized, floating, raw_output_time
        )
    )
    print(
        "PASS: voter signed_score=-6 fall_alarm=0 vote_output_time_ps={} update_latency_ps={}".format(
            vote_output_time, int(vote_output_time) - int(raw_output_time)
        )
    )


if __name__ == "__main__":
    main()
