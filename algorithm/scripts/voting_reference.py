#!/usr/bin/env python3
"""Independent golden model and deterministic vector generator for output_voter."""

import argparse
import random
from pathlib import Path


class VotingReference:
    """Bit-exact valid-driven sliding 3-of-5 voter."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.history = []
        self.alarm = 0

    def clock(self, reset_n, valid, signed_score):
        if not reset_n:
            self.reset()
            return self.alarm, 0, 0, 0

        output_valid = 0
        if valid:
            raw_fall = int(signed_score > 0)
            self.history.append(raw_fall)
            self.history = self.history[-5:]
            if len(self.history) < 5:
                self.alarm = raw_fall
            else:
                self.alarm = int(sum(self.history) >= 3)
            output_valid = 1

        packed_history = 0
        for bit in self.history:
            packed_history = ((packed_history << 1) | bit) & 0x1F
        return self.alarm, output_valid, len(self.history), packed_history


def append_row(rows, model, reset_n, valid, score):
    alarm, alarm_valid, count, history = model.clock(reset_n, valid, score)
    rows.append((reset_n, valid, score, alarm, alarm_valid, count, history))


def build_vectors(seed, random_cycles):
    model = VotingReference()
    rows = []

    # Reset, signed-zero, signed-negative 0xFA, warm-up, and valid-gap cases.
    append_row(rows, model, 0, 0, 0)
    append_row(rows, model, 0, 1, 127)
    append_row(rows, model, 1, 0, 0)
    append_row(rows, model, 1, 1, 0)
    append_row(rows, model, 1, 0, 127)
    append_row(rows, model, 1, 1, -6)
    append_row(rows, model, 1, 1, 9)
    append_row(rows, model, 1, 0, -128)
    append_row(rows, model, 1, 1, 4)
    append_row(rows, model, 1, 1, -1)
    append_row(rows, model, 1, 1, 1)

    # Exhaust every possible full five-vote history.  A gap after the second
    # vote proves that invalid cycles do not consume a history position.
    for pattern in range(32):
        append_row(rows, model, 0, 0, 0)
        append_row(rows, model, 1, 0, 0)
        for index in range(5):
            bit = (pattern >> (4 - index)) & 1
            append_row(rows, model, 1, 1, 7 if bit else -7)
            if index == 1:
                append_row(rows, model, 1, 0, 127 if bit else -128)

    rng = random.Random(seed)
    for _ in range(random_cycles):
        reset_n = int(rng.random() >= 0.015)
        valid = int(rng.random() < 0.72)
        score = rng.randint(-128, 127)
        append_row(rows, model, reset_n, valid, score)

    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=260807)
    parser.add_argument("--random-cycles", type=int, default=4096)
    args = parser.parse_args()

    rows = build_vectors(args.seed, args.random_cycles)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="ascii", newline="\n") as stream:
        for row in rows:
            stream.write("{} {} {} {} {} {} {}\n".format(*row))

    print("VOTING_VECTOR_PASS seed={} rows={} output={}".format(
        args.seed, len(rows), args.output
    ))


if __name__ == "__main__":
    main()
