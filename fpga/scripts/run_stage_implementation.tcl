# Clean synthesis, implementation, timing, utilization, and vectorless power
# reporting for a standalone CDD-only or CNN-only project.
# Required: RADAR_STAGE, RADAR_BUILD_DIR, RADAR_REPORT_DIR.

foreach required_var {RADAR_STAGE RADAR_BUILD_DIR RADAR_REPORT_DIR} {
    if {![info exists ::env($required_var)] || $::env($required_var) eq ""} {
        error "Missing required environment variable $required_var"
    }
}

set stage [string tolower $::env(RADAR_STAGE)]
if {$stage eq "cdd"} {
    set project_name ZC702_CDD_ONLY
    set top_name cdd_only_top
} elseif {$stage eq "cnn"} {
    set project_name ZC702_CNN_ONLY
    set top_name cnn_only_top
} else {
    error "RADAR_STAGE must be cdd or cnn"
}

set build_root  [file normalize $::env(RADAR_BUILD_DIR)]
set report_dir  [file normalize $::env(RADAR_REPORT_DIR)]
set project_file [file join $build_root $project_name ${project_name}.xpr]
file mkdir $report_dir

open_project $project_file
reset_run synth_1
launch_runs synth_1 -jobs 16
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} { error "Synthesis failed" }

launch_runs impl_1 -to_step {phys_opt_design (Post-Route)} -jobs 16
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} { error "Implementation failed" }

open_run impl_1
set prefix $top_name
set timing_file [file join $report_dir ${prefix}_timing_summary_postroute_physopt.rpt]
set check_file [file join $report_dir ${prefix}_check_timing_internal.rpt]
set power_file [file join $report_dir ${prefix}_power_vectorless_postroute_physopt.rpt]
set route_file [file join $report_dir ${prefix}_route_status.rpt]
set drc_file [file join $report_dir ${prefix}_drc.rpt]
set methodology_file [file join $report_dir ${prefix}_methodology.rpt]

report_timing_summary -delay_type min_max -max_paths 20 -report_unconstrained \
    -warn_on_violation -file $timing_file
report_utilization -hierarchical -file [file join $report_dir ${prefix}_utilization_postroute_physopt.rpt]
report_utilization -hierarchical -hierarchical_depth 12 \
    -file [file join $report_dir ${prefix}_utilization_hierarchy_deep.rpt]
report_clock_utilization -file [file join $report_dir ${prefix}_clock_utilization.rpt]
report_route_status -file $route_file
report_drc -file $drc_file
report_methodology -file $methodology_file
check_timing -override_defaults {no_clock constant_clock unconstrained_internal_endpoints} -file $check_file
report_power -file $power_file

set timing_fp [open $timing_file r]
set timing_text [read $timing_fp]
close $timing_fp
set numeric {-?[0-9]+(?:\.[0-9]+)?}
set summary_pattern [format {(?m)^\s*(%s)\s+(%s)\s+([0-9]+)\s+([0-9]+)\s+(%s)\s+(%s)\s+([0-9]+)\s+([0-9]+)\s+(%s)\s+(%s)\s+([0-9]+)\s+([0-9]+)\s*$} \
    $numeric $numeric $numeric $numeric $numeric $numeric]
if {![regexp $summary_pattern $timing_text matched wns tns setup_fail setup_total whs ths hold_fail hold_total wpws tpws pulse_fail pulse_total]} {
    error "Could not parse timing summary"
}

set check_fp [open $check_file r]
set check_text [read $check_fp]
close $check_fp
foreach check_name {no_clock constant_clock unconstrained_internal_endpoints} {
    set check_pattern [format {checking %s \(([0-9]+)\)} $check_name]
    if {![regexp $check_pattern $check_text ignored count] || $count != 0} {
        error "Internal timing coverage failed for $check_name"
    }
}

set power_fp [open $power_file r]
set power_text [read $power_fp]
close $power_fp
foreach {label pattern variable} [list \
    total {(?m)^\|\s*Total On-Chip Power \(W\)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|} total_power \
    dynamic {(?m)^\|\s*Dynamic \(W\)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|} dynamic_power \
    static {(?m)^\|\s*Device Static \(W\)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|} static_power] {
    if {![regexp $pattern $power_text ignored value]} { error "Could not parse $label power" }
    set $variable $value
}

puts "STAGE=$stage WNS_NS=$wns TNS_NS=$tns SETUP_FAIL=$setup_fail WHS_NS=$whs THS_NS=$ths HOLD_FAIL=$hold_fail WPWS_NS=$wpws TPWS_NS=$tpws PULSE_FAIL=$pulse_fail"
puts "STAGE=$stage POWER_TOTAL_W=$total_power DYNAMIC_W=$dynamic_power DEVICE_STATIC_W=$static_power"
if {$setup_fail != 0 || $hold_fail != 0 || $pulse_fail != 0 || $wns < 0.0 || $whs < 0.0 || $wpws < 0.0} {
    error "Stage timing sign-off failed"
}

set route_fp [open $route_file r]
set route_text [read $route_fp]
close $route_fp
if {![regexp {# of nets with routing errors\.\.+\s*:\s*0\s*:} $route_text]} {
    error "Stage route-status report is not fully routed"
}

set drc_fp [open $drc_file r]
set drc_text [read $drc_fp]
close $drc_fp
set drc_hits [regexp -all -inline -nocase {(?m)^\s*\|\s*([^|]+?)\s*\|\s*(Error|Critical Warning)\s*\|} $drc_text]
for {set i 0} {$i < [llength $drc_hits]} {incr i 3} {
    set rule_id [string toupper [string trim [lindex $drc_hits [expr {$i + 1}]]]]
    if {$rule_id ni {NSTD-1 UCIO-1}} {
        error "Unexpected stage DRC Error/Critical Warning: $rule_id"
    }
}

set methodology_fp [open $methodology_file r]
set methodology_text [read $methodology_fp]
close $methodology_fp
if {[regexp -nocase {(?m)^\s*\|\s*[^|]+\|\s*(Error|Critical Warning)\s*\|} $methodology_text]} {
    error "Stage methodology report contains an Error or Critical Warning"
}

if {$stage eq "cdd"} {
    set expected_power {0.213 0.107 0.106}
} else {
    set expected_power {0.269 0.163 0.106}
}
if {[list $total_power $dynamic_power $static_power] ne $expected_power} {
    error "Stage power differs from frozen $stage result: $total_power/$dynamic_power/$static_power W"
}

write_checkpoint -force [file join $report_dir ${prefix}_postroute_physopt.dcp]
write_verilog -force -mode timesim -sdf_anno true [file join $report_dir ${prefix}_postroute_timesim.v]
write_sdf -force [file join $report_dir ${prefix}_postroute.sdf]
set fp [open [file join $report_dir VIVADO_VERSION.txt] w]
puts $fp [version]
close $fp
set fp [open [file join $report_dir SOURCE_FILESET.txt] w]
puts $fp "top=$top_name"
foreach f [get_files -of_objects [get_filesets sources_1]] { puts $fp [get_property NAME $f] }
close $fp

close_project
puts "STAGE_IMPLEMENTATION_PASS=$stage"
exit 0
