#!/usr/bin/env python3
"""Build the two Vivado ROM images from the exported Light-STNet parameters.

The script has no third-party dependencies.  It validates every quantized
value, converts the exported power-of-two scale ratios to right-shift counts,
and reproduces the deployed 144-bit weight ROM and 15-bit bias/shift ROM.
"""

import argparse
import hashlib
import math
from pathlib import Path
from typing import Iterable, List, Sequence


LAYER_COUNTS = (4, 8, 16, 32, 32, 32, 32, 1)
EXPECTED_WEIGHT_COUNTS = (36, 288, 576, 1152, 384, 384, 1024, 32)
EXPECTED_WEIGHTS_SHA256 = (
    "99dd90204b9c90d21c02113a6f428d19cce06f5f0f7a33b95bdd749bb1cc2d40"
)
EXPECTED_BN_SHA256 = (
    "09b6674e681af57770d39260dae676c3a09cd1bf2f24fded911d78b864ea959b"
)


def read_numbers(path: Path) -> List[float]:
    try:
        return [float(token) for token in path.read_text(encoding="utf-8").split()]
    except FileNotFoundError as exc:
        raise SystemExit("missing exported parameter: {}".format(path)) from exc


def require_integral(values: Iterable[float], low: int, high: int, label: str) -> List[int]:
    result = []
    for index, value in enumerate(values):
        rounded = int(round(value))
        if abs(value - rounded) > 1.0e-6 or not low <= rounded <= high:
            raise SystemExit(
                "{}[{}]={} is not an integer in [{}, {}]".format(
                    label, index, value, low, high
                )
            )
        result.append(rounded)
    return result


def scale_to_shift(value: float, label: str) -> int:
    if value <= 0.0:
        raise SystemExit("{}={} is not positive".format(label, value))
    shift = int(round(-math.log(value, 2.0)))
    reference = 2.0 ** (-shift)
    if not 0 <= shift <= 7 or abs(value - reference) > max(1.0e-6, reference * 1.0e-3):
        raise SystemExit(
            "{}={} is not a supported 3-bit power-of-two right shift".format(label, value)
        )
    return shift


def pack_int4_row(payload: Sequence[int], payload_width: int) -> int:
    if len(payload) != payload_width:
        raise ValueError("payload width mismatch")
    value = 0
    for index, item in enumerate(payload):
        value |= (item & 0xF) << (4 * index)
    return value


def grouped_rows(values: Sequence[int], payload_width: int) -> List[int]:
    if len(values) % payload_width:
        raise SystemExit(
            "{} weights are not divisible by the {}-weight ROM payload".format(
                len(values), payload_width
            )
        )
    return [
        pack_int4_row(values[offset : offset + payload_width], payload_width)
        for offset in range(0, len(values), payload_width)
    ]


def coe_bytes(entries: Sequence[int], hex_width: int, vector_header: bytes) -> bytes:
    lines = [b"memory_initialization_radix  = 16;\r\n", vector_header]
    for index, entry in enumerate(entries):
        suffix = b";" if index == len(entries) - 1 else b",\r\n"
        lines.append(("{:0{}X}".format(entry, hex_width)).encode("ascii") + suffix)
    return b"".join(lines)


def readmemh_bytes(entries: Sequence[int], hex_width: int) -> bytes:
    return b"".join(
        ("{:0{}X}\n".format(entry, hex_width)).encode("ascii") for entry in entries
    )


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    script_dir = Path(__file__).resolve().parent
    parser.add_argument(
        "--parameters",
        type=Path,
        default=script_dir.parent / "exported_params",
        help="directory containing layer_N_{weight,bias,scale_parameters}.txt",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=script_dir.parents[1] / "fpga" / "mem",
        help="destination directory for weights_all.coe and BN_all.coe",
    )
    args = parser.parse_args()

    weights_by_layer: List[List[int]] = []
    biases: List[int] = []
    shifts: List[int] = []

    for layer, (filter_count, weight_count) in enumerate(
        zip(LAYER_COUNTS, EXPECTED_WEIGHT_COUNTS)
    ):
        weights = require_integral(
            read_numbers(args.parameters / "layer_{}_weight.txt".format(layer)),
            -8,
            7,
            "layer_{}_weight".format(layer),
        )
        layer_biases = require_integral(
            read_numbers(args.parameters / "layer_{}_bias.txt".format(layer)),
            -2048,
            2047,
            "layer_{}_bias".format(layer),
        )
        layer_scales = read_numbers(
            args.parameters / "layer_{}_scale_parameters.txt".format(layer)
        )

        if len(weights) != weight_count:
            raise SystemExit(
                "layer {}: expected {} weights, found {}".format(
                    layer, weight_count, len(weights)
                )
            )
        if len(layer_biases) != filter_count or len(layer_scales) != filter_count:
            raise SystemExit(
                "layer {}: expected {} bias/scale entries, found {}/{}".format(
                    layer, filter_count, len(layer_biases), len(layer_scales)
                )
            )

        weights_by_layer.append(weights)
        biases.extend(layer_biases)
        shifts.extend(
            scale_to_shift(value, "layer_{}_scale[{}]".format(layer, index))
            for index, value in enumerate(layer_scales)
        )

    # ROM addresses 0..56: four 2-D layers, 36 int4 values per 144-bit word.
    # Addresses 57..88: two 1-D layers, 24 values plus 48 zero padding bits.
    # Addresses 89..121: two FC layers, 32 values plus 16 zero padding bits.
    weight_rows = grouped_rows(sum(weights_by_layer[0:4], []), 36)
    weight_rows.extend(grouped_rows(sum(weights_by_layer[4:6], []), 24))
    weight_rows.extend(grouped_rows(sum(weights_by_layer[6:8], []), 32))
    if len(weight_rows) != 122:
        raise SystemExit("expected 122 weight-ROM words, built {}".format(len(weight_rows)))

    bn_rows = [((shift & 0x7) << 12) | (bias & 0xFFF) for bias, shift in zip(biases, shifts)]
    if len(bn_rows) != 157:
        raise SystemExit("expected 157 BN-ROM words, built {}".format(len(bn_rows)))

    weight_data = coe_bytes(
        weight_rows, 36, b"memory_initialization_vector =\r\n"
    )
    bn_data = coe_bytes(bn_rows, 4, b"memory_initialization_vector = \r\n")

    args.output.mkdir(parents=True, exist_ok=True)
    weight_path = args.output / "weights_all.coe"
    bn_path = args.output / "BN_all.coe"
    weight_path.write_bytes(weight_data)
    bn_path.write_bytes(bn_data)
    (args.output / "weights_all.mem").write_bytes(readmemh_bytes(weight_rows, 36))
    (args.output / "BN_all.mem").write_bytes(readmemh_bytes(bn_rows, 4))

    weight_hash = sha256(weight_data)
    bn_hash = sha256(bn_data)
    try:
        weight_display = weight_path.resolve().relative_to(Path.cwd().resolve())
        bn_display = bn_path.resolve().relative_to(Path.cwd().resolve())
    except ValueError:
        weight_display = weight_path
        bn_display = bn_path
    print("{}  {}".format(weight_hash, weight_display))
    print("{}  {}".format(bn_hash, bn_display))
    if weight_hash != EXPECTED_WEIGHTS_SHA256 or bn_hash != EXPECTED_BN_SHA256:
        raise SystemExit("generated ROM hashes do not match the deployed Vivado images")
    print("PASS: generated ROM images are byte-identical to the deployed images")


if __name__ == "__main__":
    main()
