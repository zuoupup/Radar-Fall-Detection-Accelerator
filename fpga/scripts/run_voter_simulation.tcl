# Run the deterministic Python-golden-vector output-voter regression in XSim.

set script_dir [file dirname [file normalize [info script]]]
set repo_root  [file normalize [file join $script_dir ../..]]
if {[info exists ::env(RADAR_BUILD_DIR)]} {
    set build_root [file normalize $::env(RADAR_BUILD_DIR)]
} else {
    set build_root [file join $repo_root build vivado]
}
set project_file [file join $build_root ZC702_RADAR ZC702_RADAR.xpr]
set vector_file [file join $repo_root examples voting voting_vectors.txt]

open_project $project_file
set_property top tb_output_voter [get_filesets sim_1]
set xsim_plusargs [join [list -testplusarg "VECTOR_FILE=$vector_file"] " "]
set_property -name xsim.simulate.xsim.more_options \
    -value $xsim_plusargs \
    -objects [get_filesets sim_1]
update_compile_order -fileset sim_1
launch_simulation -simset sim_1 -mode behavioral
run all
close_sim
set_property top tb_fullpath_latency_aligned [get_filesets sim_1]
close_project
puts "VOTER_SIMULATION_COMPLETED=$vector_file"
