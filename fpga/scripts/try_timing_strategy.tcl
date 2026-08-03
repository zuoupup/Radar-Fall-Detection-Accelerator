# Try one implementation strategy from an existing clean synthesis run.
# Usage:
#   vivado -mode batch -source fpga/scripts/try_timing_strategy.tcl \
#       -tclargs <run_name> <strategy_name>

set script_dir [file dirname [file normalize [info script]]]
set repo_root  [file normalize [file join $script_dir ../..]]
if {![info exists ::env(RADAR_BUILD_DIR)]} {
    error "RADAR_BUILD_DIR must identify an existing clean Vivado build"
}
if {$argc != 2} {
    error "Expected: <run_name> <strategy_name>"
}

set build_root   [file normalize $::env(RADAR_BUILD_DIR)]
set project_file [file join $build_root ZC702_RADAR ZC702_RADAR.xpr]
set run_name      [lindex $argv 0]
set strategy_name [lindex $argv 1]
set report_dir    [file join $repo_root reports rebuild timing_trials $run_name]
file mkdir $report_dir

open_project $project_file
if {[llength [get_runs -quiet $run_name]] != 0} {
    error "Run already exists: $run_name"
}
create_run $run_name -parent_run synth_1 -flow {Vivado Implementation 2025} \
    -strategy $strategy_name
set_property STEPS.POST_ROUTE_PHYS_OPT_DESIGN.IS_ENABLED true [get_runs $run_name]
set_property STEPS.POST_ROUTE_PHYS_OPT_DESIGN.ARGS.DIRECTIVE AggressiveExplore \
    [get_runs $run_name]

launch_runs $run_name -to_step {phys_opt_design (Post-Route)} -jobs 16
wait_on_run $run_name
if {[get_property PROGRESS [get_runs $run_name]] ne "100%"} {
    error "Implementation run failed: $run_name"
}

open_run $run_name
report_timing_summary -delay_type min_max -max_paths 20 -report_unconstrained \
    -warn_on_violation -file [file join $report_dir timing_summary.rpt]
report_route_status -file [file join $report_dir route_status.rpt]
report_utilization -hierarchical -file [file join $report_dir utilization.rpt]
report_power -file [file join $report_dir power.rpt]

set wns [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
set whs [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
puts "TRIAL_RESULT RUN=$run_name STRATEGY=$strategy_name WNS_NS=$wns WHS_NS=$whs"
close_project
