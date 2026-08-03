#!/usr/bin/env python3
"""Create publishable Vivado report copies without host-specific metadata."""

import argparse
import hashlib
import re
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input-dir", default="reports/rebuild/vivado_2025.1"
    )
    parser.add_argument(
        "--output-dir", default="reports/golden_vivado_2025.1"
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    report_paths = sorted(input_dir.glob("*.rpt"))
    if not report_paths:
        raise SystemExit("No Vivado .rpt files found in {}".format(input_dir))

    records = []
    for source in report_paths:
        text = source.read_text(encoding="utf-8", errors="strict")
        text = re.sub(
            r"(?m)^\| Host\s*:.*$",
            "| Host             : redacted for public release",
            text,
        )
        text = re.sub(
            r"(?i)[A-Z]:/[^|\r\n]*/reports/rebuild/vivado_2025\.1/",
            "reports/golden_vivado_2025.1/",
            text,
        )
        text = "\n".join(line.rstrip(" \t") for line in text.splitlines()) + "\n"
        destination = output_dir / source.name
        with destination.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        records.append(
            (source.name, sha256(source), sha256(destination))
        )

    provenance = output_dir / "REPORT_PROVENANCE.sha256"
    lines = [
        "# filename  raw-local-sha256  published-redacted-sha256",
    ]
    lines.extend("{}  {}  {}".format(*record) for record in records)
    with provenance.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(lines) + "\n")
    print("WROTE {} sanitized reports".format(len(records)))


if __name__ == "__main__":
    main()
