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


def sanitize_source_fileset(text):
    """Convert Vivado's absolute source inventory to repository-relative paths."""

    sanitized = []
    for raw_line in text.splitlines():
        line = raw_line.strip().replace("\\", "/")
        if not line or line.startswith("top="):
            sanitized.append(line)
            continue
        marker = "/Radar-Fall-Detection-Accelerator/"
        marker_index = line.lower().find(marker.lower())
        if marker_index < 0:
            raise SystemExit(
                "Cannot safely make SOURCE_FILESET.txt repository-relative: {}".format(
                    raw_line
                )
            )
        sanitized.append(line[marker_index + len(marker) :])
    return "\n".join(sanitized) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input-dir", default="reports/rebuild/vivado_2025.1"
    )
    parser.add_argument(
        "--output-dir", default="reports/golden_vivado_2025.1"
    )
    parser.add_argument(
        "--public-prefix",
        default="reports/golden_vivado_2025.1",
        help="repository-relative directory shown in redacted command paths",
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

        # Vivado records the local report or checkpoint path in Command and
        # audit headers.  Preserve the basename while removing the drive,
        # username, subst mapping, and workspace hierarchy.  This handles
        # native Windows and WSL-style absolute paths.
        absolute_path = re.compile(
            r"(?i)(?:[A-Z]:[/\\]|/mnt/[a-z]/)[^|\r\n\s]+"
        )

        def redact_path(match):
            normalized = match.group(0).replace("\\", "/").rstrip(",;)")
            basename = normalized.rsplit("/", 1)[-1]
            suffix = match.group(0)[len(match.group(0).rstrip(",;)")) :]
            return "{}/{}{}".format(
                args.public_prefix.rstrip("/"), basename, suffix
            )

        text = absolute_path.sub(redact_path, text)
        text = "\n".join(line.rstrip(" \t") for line in text.splitlines()) + "\n"
        destination = output_dir / source.name
        with destination.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        records.append(
            (source.name, sha256(source), sha256(destination))
        )

    source_fileset = input_dir / "SOURCE_FILESET.txt"
    if source_fileset.exists():
        destination = output_dir / source_fileset.name
        with destination.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(
                sanitize_source_fileset(
                    source_fileset.read_text(encoding="utf-8", errors="strict")
                )
            )
        records.append(
            (source_fileset.name, sha256(source_fileset), sha256(destination))
        )

    version_file = input_dir / "VIVADO_VERSION.txt"
    if version_file.exists():
        destination = output_dir / version_file.name
        version_text = (
            "\n".join(
                line.rstrip(" \t")
                for line in version_file.read_text(
                    encoding="utf-8", errors="strict"
                ).splitlines()
            )
            + "\n"
        )
        with destination.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(version_text)
        records.append((version_file.name, sha256(version_file), sha256(destination)))

    records.sort(key=lambda record: record[0])
    provenance = output_dir / "REPORT_PROVENANCE.sha256"
    lines = [
        "# filename  raw-local-sha256  published-redacted-sha256",
    ]
    lines.extend("{}  {}  {}".format(*record) for record in records)
    with provenance.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(lines) + "\n")
    print("WROTE {} sanitized Vivado artifacts".format(len(records)))


if __name__ == "__main__":
    main()
