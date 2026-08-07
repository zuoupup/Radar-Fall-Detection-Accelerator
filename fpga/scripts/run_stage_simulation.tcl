# Run the behavioral latency regression for a standalone stage project.
# Required: RADAR_STAGE, RADAR_BUILD_DIR, RADAR_EVENT_FILE.

set script_dir [file dirname [file normalize [info script]]]
set repo_root  [file normalize [file join $script_dir ../..]]
foreach required_var {RADAR_STAGE RADAR_BUILD_DIR RADAR_EVENT_FILE} {
    if {![info exists ::env($required_var)] || $::env($required_var) eq ""} {
        error "Missing required environment variable $required_var"
    }
}

set stage [string tolower $::env(RADAR_STAGE)]
if {$stage eq "cdd"} {
    set project_name ZC702_CDD_ONLY
    set tb_name tb_cdd_only_latency
} elseif {$stage eq "cnn"} {
    set project_name ZC702_CNN_ONLY
    set tb_name tb_cnn_only_latency
} else {
    error "RADAR_STAGE must be cdd or cnn"
}

set project_file [file join [file normalize $::env(RADAR_BUILD_DIR)] $project_name ${project_name}.xpr]
set input_file [file join $repo_root examples sample_input full_path_16x62x50_u8.txt]
set event_file [file normalize $::env(RADAR_EVENT_FILE)]
file mkdir [file dirname $event_file]

open_project $project_file
set_property top $tb_name [get_filesets sim_1]
update_compile_order -fileset sim_1
set xsim_plusargs [join [list \
    -testplusarg "INPUT_FILE=$input_file" \
    -testplusarg "EVENT_FILE=$event_file"] " "]
set_property -name xsim.simulate.xsim.more_options -value $xsim_plusargs -objects [get_filesets sim_1]
launch_simulation -simset sim_1 -mode behavioral
run all
close_sim
close_project
puts "STAGE_SIMULATION_COMPLETED=$event_file"
exit 0
