# Run the full CDD -> trigger -> Light-STNet regression with Vivado XSim.

set script_dir [file dirname [file normalize [info script]]]
set repo_root  [file normalize [file join $script_dir ../..]]
if {[info exists ::env(RADAR_BUILD_DIR)]} {
    set build_root [file normalize $::env(RADAR_BUILD_DIR)]
} else {
    set build_root [file join $repo_root build vivado]
}
set project_file [file join $build_root ZC702_RADAR ZC702_RADAR.xpr]
set input_file   [file join $repo_root examples sample_input full_path_16x62x50_u8.txt]
if {[info exists ::env(RADAR_EVENT_FILE)]} {
    set event_file [file normalize $::env(RADAR_EVENT_FILE)]
} else {
    set event_file [file join $repo_root reports rebuild vivado_fullpath_events.csv]
}
file mkdir [file dirname $event_file]

open_project $project_file
set_property top tb_fullpath_latency_aligned [get_filesets sim_1]
update_compile_order -fileset sim_1
set xsim_plusargs [join [list \
    -testplusarg "INPUT_FILE=$input_file" \
    -testplusarg "EVENT_FILE=$event_file"] " "]
set_property -name xsim.simulate.xsim.more_options \
    -value $xsim_plusargs \
    -objects [get_filesets sim_1]
launch_simulation -simset sim_1 -mode behavioral
run all
close_sim
close_project
puts "VIVADO_SIMULATION_COMPLETED=$event_file"
