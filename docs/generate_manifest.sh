#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
output="$repo_root/docs/release_manifest.sha256"
temporary=$(mktemp)
trap 'rm -f "$temporary"' EXIT

cd "$repo_root"
find . -type f \
    ! -path './.git' \
    ! -path './.git/*' \
    ! -path './.Xil/*' \
    ! -path './build/*' \
    ! -path '*/__pycache__/*' \
    ! -path './.venv/*' \
    ! -path './reports/source_audit/*' \
    ! -path './reports/rebuild/vivado_2025.1/*' \
    ! -path './reports/rebuild/timing_trials/*' \
    ! -path './docs/release_manifest.sha256' \
    ! -name '*.jou' \
    ! -name '*.log' \
    ! -name '*.pyc' \
    ! -name '*.pyo' \
    ! -name 'dfx_runtime.txt' \
    -print0 \
    | sort -z \
    | xargs -0 sha256sum > "$temporary"

mv "$temporary" "$output"
trap - EXIT
printf 'WROTE %s\n' "$output"
