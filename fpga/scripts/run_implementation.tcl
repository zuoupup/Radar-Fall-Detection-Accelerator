# Build through post-route physical optimization, export complete reports, and
# fail if setup, hold, pulse-width, or internal timing coverage is not clean.
# The published target is an accelerator core rather than a board wrapper, so
# NSTD-1/UCIO-1 and top-level interface TIMING-18 are recorded but are not
# treated as internal-implementation failures.

set script_dir [file dirname [file normalize [info script]]]
set repo_root  [file normalize [file join $script_dir ../..]]
if {[info exists ::env(RADAR_BUILD_DIR)]} {
    set build_root [file normalize $::env(RADAR_BUILD_DIR)]
} else {
    set build_root [file join $repo_root build vivado]
}
set project_file [file join $build_root ZC702_RADAR ZC702_RADAR.xpr]
if {[info exists ::env(RADAR_REPORT_DIR)]} {
    set report_dir [file normalize $::env(RADAR_REPORT_DIR)]
} else {
    set report_dir [file join $repo_root reports rebuild vivado_2025.1]
}
file mkdir $report_dir

if {![file exists $project_file]} {
    error "Project not found: $project_file. Run create_project.tcl first."
}

open_project $project_file
reset_run synth_1
launch_runs synth_1 -jobs 16
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {
    error "Synthesis failed"
}

launch_runs impl_1 -to_step {phys_opt_design (Post-Route)} -jobs 16
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {
    error "Implementation failed"
}

open_run impl_1
set timing_file [file join $report_dir CNN_top_timing_summary_postroute_physopt.rpt]
report_timing_summary -delay_type min_max -max_paths 20 \
    -report_unconstrained -warn_on_violation -file $timing_file
report_utilization -hierarchical \
    -file [file join $report_dir CNN_top_utilization_postroute_physopt.rpt]
report_utilization -hierarchical -hierarchical_depth 12 \
    -file [file join $report_dir CNN_top_utilization_hierarchy_deep.rpt]
report_clock_utilization \
    -file [file join $report_dir CNN_top_clock_utilization_postroute_physopt.rpt]
report_route_status \
    -file [file join $report_dir CNN_top_route_status_postroute_physopt.rpt]
report_drc \
    -file [file join $report_dir CNN_top_drc_postroute_physopt.rpt]
report_methodology \
    -file [file join $report_dir CNN_top_methodology_postroute_physopt.rpt]
report_cdc -details \
    -file [file join $report_dir CNN_top_cdc_postroute_physopt.rpt]
report_clock_interaction \
    -file [file join $report_dir CNN_top_clock_interaction_postroute_physopt.rpt]
report_exceptions \
    -file [file join $report_dir CNN_top_exceptions_postroute_physopt.rpt]
check_timing -override_defaults {no_clock constant_clock unconstrained_internal_endpoints} \
    -file [file join $report_dir CNN_top_check_timing_internal.rpt]
set power_file [file join $report_dir CNN_top_power_postroute_physopt.rpt]
report_power -file $power_file

set timing_fp [open $timing_file r]
set timing_text [read $timing_fp]
close $timing_fp
set numeric {-?[0-9]+(?:\.[0-9]+)?}
set summary_pattern [format {(?m)^\s*(%s)\s+(%s)\s+([0-9]+)\s+([0-9]+)\s+(%s)\s+(%s)\s+([0-9]+)\s+([0-9]+)\s+(%s)\s+(%s)\s+([0-9]+)\s+([0-9]+)\s*$} \
    $numeric $numeric $numeric $numeric $numeric $numeric]
if {![regexp $summary_pattern $timing_text matched wns tns setup_fail setup_total whs ths hold_fail hold_total wpws tpws pulse_fail pulse_total]} {
    error "Could not parse the Design Timing Summary in $timing_file"
}

set check_file [file join $report_dir CNN_top_check_timing_internal.rpt]
set check_fp [open $check_file r]
set check_text [read $check_fp]
close $check_fp
foreach check_name {no_clock constant_clock unconstrained_internal_endpoints} {
    set check_pattern [format {checking %s \(([0-9]+)\)} $check_name]
    if {![regexp $check_pattern $check_text ignored count]} {
        error "Could not parse $check_name coverage from $check_file"
    }
    if {$count != 0} {
        error "$check_name has $count uncovered objects"
    }
}

set drc_file [file join $report_dir CNN_top_drc_postroute_physopt.rpt]
set drc_fp [open $drc_file r]
set drc_text [read $drc_fp]
close $drc_fp
set gate_failures [list]
set drc_hits [regexp -all -inline -nocase {(?m)^\s*\|\s*([^|]+?)\s*\|\s*(Error|Critical Warning)\s*\|} $drc_text]
for {set i 0} {$i < [llength $drc_hits]} {incr i 3} {
    set rule_id [string toupper [string trim [lindex $drc_hits [expr {$i + 1}]]]]
    set severity [string trim [lindex $drc_hits [expr {$i + 2}]]]
    if {$rule_id in {NSTD-1 UCIO-1}} {
        puts "ACCELERATOR_CORE_SCOPE_NOTICE=$rule_id $severity"
    } else {
        lappend gate_failures "DRC $rule_id is $severity; see $drc_file"
    }
}

set methodology_file [file join $report_dir CNN_top_methodology_postroute_physopt.rpt]
set methodology_fp [open $methodology_file r]
set methodology_text [read $methodology_fp]
close $methodology_fp
if {[regexp -nocase {(?m)^\s*\|\s*[^|]+\|\s*(Error|Critical Warning)\s*\|} $methodology_text]} {
    lappend gate_failures "Methodology contains an Error or Critical Warning; see $methodology_file"
}
if {[regexp -nocase {(?m)^\s*\|\s*TIMING-18\s*\|\s*Warning\s*\|[^|]*\|\s*([1-9][0-9]*)\s*\|} $methodology_text ignored missing_io_delay_count]} {
    puts "ACCELERATOR_CORE_SCOPE_NOTICE=TIMING-18 PORTS=$missing_io_delay_count"
}

set power_fp [open $power_file r]
set power_text [read $power_fp]
close $power_fp
if {![regexp {(?m)^\|\s*Total On-Chip Power \(W\)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|} $power_text ignored total_power]} {
    error "Could not parse Total On-Chip Power from $power_file"
}
if {![regexp {(?m)^\|\s*Dynamic \(W\)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|} $power_text ignored dynamic_power]} {
    error "Could not parse Dynamic power from $power_file"
}
if {![regexp {(?m)^\|\s*Device Static \(W\)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|} $power_text ignored static_power]} {
    error "Could not parse Device Static power from $power_file"
}

puts "TIMING_SETUP_WNS_NS=$wns TNS_NS=$tns FAILING_ENDPOINTS=$setup_fail"
puts "TIMING_HOLD_WHS_NS=$whs THS_NS=$ths FAILING_ENDPOINTS=$hold_fail"
puts "TIMING_PULSE_WPWS_NS=$wpws TPWS_NS=$tpws FAILING_ENDPOINTS=$pulse_fail"
puts "POWER_TOTAL_W=$total_power DYNAMIC_W=$dynamic_power DEVICE_STATIC_W=$static_power"
if {$setup_fail != 0 || $hold_fail != 0 || $pulse_fail != 0 || \
    $wns < 0.0 || $whs < 0.0 || $wpws < 0.0} {
    lappend gate_failures "Timing sign-off failed"
}
if {$total_power ne "0.265" || $dynamic_power ne "0.159" || $static_power ne "0.105"} {
    lappend gate_failures "Power differs from the frozen complete-design result: total/dynamic/static=$total_power/$dynamic_power/$static_power W"
}
if {[llength $gate_failures] != 0} {
    error "Publication gates failed:\n - [join $gate_failures "\n - "]"
}

write_checkpoint -force [file join $report_dir CNN_top_postroute_physopt.dcp]
write_verilog -force -mode timesim \
    -sdf_anno true \
    [file join $report_dir CNN_top_postroute_timesim.v]
write_sdf -force [file join $report_dir CNN_top_postroute.sdf]

set version_fp [open [file join $report_dir VIVADO_VERSION.txt] w]
puts $version_fp [version]
close $version_fp

# This repository is a streaming accelerator-core benchmark.  Its top-level
# data/reset ports do not yet have board pin and I/O-delay constraints, so the
# default flow intentionally does not write a bitstream.  Enabling this switch
# must not be used to downgrade NSTD-1/UCIO-1 severities.
if {[info exists ::env(RADAR_GENERATE_BITSTREAM)] && $::env(RADAR_GENERATE_BITSTREAM) eq "1"} {
    write_bitstream -force [file join $report_dir CNN_top.bit]
}

close_project
puts "IMPLEMENTATION_PASS"
