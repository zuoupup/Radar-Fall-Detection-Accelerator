# Audit the output voter in a routed Vivado checkpoint.
#
# Required environment variables:
#   RADAR_DCP_PATH   absolute path to the routed checkpoint
#   RADAR_REPORT_DIR output directory for the audit reports

foreach required_var {RADAR_DCP_PATH RADAR_REPORT_DIR} {
    if {![info exists ::env($required_var)] || $::env($required_var) eq ""} {
        error "Missing required environment variable $required_var"
    }
}

set dcp_path   [file normalize $::env(RADAR_DCP_PATH)]
set report_dir [file normalize $::env(RADAR_REPORT_DIR)]
file mkdir $report_dir

open_checkpoint $dcp_path

set audit_path [file join $report_dir VOTER_NETLIST_PRESENCE.rpt]
set fp [open $audit_path w]

puts $fp "Vivado version: [version -short]"
puts $fp "Part: [get_property PART [current_design]]"
puts $fp "Top: [get_property TOP [current_design]]"
puts $fp "Checkpoint: $dcp_path"
puts $fp ""

set voter_hier [get_cells -hier -quiet -filter {NAME =~ *u_output_voter*}]
set voter_ref  [get_cells -hier -quiet -filter {REF_NAME == output_voter || ORIG_REF_NAME == output_voter}]
set alarm_port [get_ports -quiet fall_alarm]
set valid_port [get_ports -quiet fall_alarm_valid]

puts $fp "Hierarchy-name matches (*u_output_voter*): [llength $voter_hier]"
foreach c $voter_hier {
    puts $fp "  [get_property NAME $c] | REF_NAME=[get_property REF_NAME $c] | ORIG_REF_NAME=[get_property ORIG_REF_NAME $c] | IS_PRIMITIVE=[get_property IS_PRIMITIVE $c]"
}
puts $fp "Reference-name matches (output_voter): [llength $voter_ref]"
foreach c $voter_ref {
    puts $fp "  [get_property NAME $c] | REF_NAME=[get_property REF_NAME $c] | ORIG_REF_NAME=[get_property ORIG_REF_NAME $c] | IS_PRIMITIVE=[get_property IS_PRIMITIVE $c]"
}

puts $fp ""
puts $fp "Top output ports:"
foreach p [concat $alarm_port $valid_port] {
    set nets [get_nets -quiet -of_objects $p]
    puts $fp "  [get_property NAME $p] | nets=[join $nets {, }]"
    foreach n $nets {
        set drivers [get_pins -quiet -leaf -of_objects $n -filter {DIRECTION == OUT}]
        puts $fp "    net [get_property NAME $n] leaf drivers=[join $drivers {, }]"
    }
}

puts $fp ""
puts $fp "Sequential/logic cells whose hierarchical name contains u_output_voter:"
set voter_leaf [get_cells -hier -quiet -filter {NAME =~ *u_output_voter/* && IS_PRIMITIVE}]
puts $fp "Leaf primitive count: [llength $voter_leaf]"
foreach c $voter_leaf {
    puts $fp "  [get_property NAME $c] | REF_NAME=[get_property REF_NAME $c]"
}

set alarm_fanin [all_fanin -quiet -flat -to $alarm_port]
set valid_fanin [all_fanin -quiet -flat -to $valid_port]
puts $fp ""
puts $fp "fall_alarm flat fan-in object count: [llength $alarm_fanin]"
puts $fp "fall_alarm voter-named fan-in objects: [llength [lsearch -all -inline -glob $alarm_fanin *u_output_voter*]]"
puts $fp "fall_alarm_valid flat fan-in object count: [llength $valid_fanin]"
puts $fp "fall_alarm_valid voter-named fan-in objects: [llength [lsearch -all -inline -glob $valid_fanin *u_output_voter*]]"

set pass [expr {
    [llength $voter_hier] > 0 &&
    [llength $voter_leaf] > 0 &&
    [llength $alarm_port] == 1 &&
    [llength $valid_port] == 1 &&
    [llength [lsearch -all -inline -glob $alarm_fanin *u_output_voter*]] > 0 &&
    [llength [lsearch -all -inline -glob $valid_fanin *u_output_voter*]] > 0
}]

puts $fp ""
puts $fp "AUDIT_RESULT: [expr {$pass ? {PASS} : {FAIL}}]"
close $fp

if {[llength $voter_hier] > 0} {
    report_utilization -cells $voter_hier -file [file join $report_dir VOTER_UTILIZATION.rpt]
}

if {!$pass} {
    error "Post-route voter presence/connectivity audit failed; see $audit_path"
}

puts "VOTER_NETLIST_AUDIT_PASS report=$audit_path"
close_design
exit 0
