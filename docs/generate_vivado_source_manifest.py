#!/usr/bin/env python3
"""Hash the repository inputs that recreate the voting-complete Vivado run."""

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/golden_vivado_2025.1/complete_voting/SOURCE_MANIFEST.sha256"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    paths = []
    for pattern in (
        "fpga/rtl/*.v",
        "fpga/constraints/*.xdc",
        "fpga/mem/*.coe",
        "fpga/mem/*.mem",
        "fpga/tb/tb_fullpath_latency_aligned.sv",
        "fpga/tb/tb_output_voter.sv",
        "fpga/scripts/create_project.tcl",
        "fpga/scripts/run_voter_simulation.tcl",
        "fpga/scripts/run_vivado_simulation.tcl",
        "fpga/scripts/run_implementation.tcl",
        "fpga/scripts/audit_voter_netlist.tcl",
        "algorithm/scripts/verify_fullpath_reference.py",
        "algorithm/scripts/voting_reference.py",
        "examples/sample_input/full_path_16x62x50_u8.txt",
        "examples/voting/voting_vectors.txt",
    ):
        matches = sorted(ROOT.glob(pattern))
        if not matches:
            raise SystemExit("manifest pattern matched no file: {}".format(pattern))
        paths.extend(matches)
    paths = sorted(set(paths), key=lambda path: path.as_posix())
    lines = []
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        lines.append("{}  {}".format(sha256(path), relative))
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("WROTE {} files to {}".format(len(paths), OUTPUT.relative_to(ROOT)))


if __name__ == "__main__":
    main()
