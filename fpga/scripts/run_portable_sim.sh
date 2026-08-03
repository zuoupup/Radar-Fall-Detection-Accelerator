#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
iverilog_bin=${IVERILOG:-iverilog}
vvp_bin=${VVP:-vvp}
simulation_image="build/portable/radar_fullpath.vvp"
event_file="reports/rebuild/portable_fullpath_events.csv"
log_file="reports/rebuild/portable_fullpath.log"

cd "$repo_root"
mkdir -p "$(dirname "$simulation_image")" "$(dirname "$event_file")"
exec > >(tee "$log_file") 2>&1

"$iverilog_bin" -V 2>&1 | sed -n '1p'
python3 --version
python3 algorithm/scripts/pack_hardware_parameters.py

"$iverilog_bin" -g2012 -Wall -Wno-timescale -s tb_fullpath_latency_aligned \
    -o "$simulation_image" \
    fpga/rtl/*.v \
    fpga/tb/sim_ip_models.sv \
    fpga/tb/tb_fullpath_latency_aligned.sv

"$vvp_bin" "$simulation_image" \
    "+INPUT_FILE=examples/sample_input/full_path_16x62x50_u8.txt" \
    "+EVENT_FILE=$event_file" \
    "+WEIGHT_MEM=fpga/mem/weights_all.mem" \
    "+BN_MEM=fpga/mem/BN_all.mem"

python3 algorithm/scripts/verify_fullpath_reference.py --events "$event_file"
