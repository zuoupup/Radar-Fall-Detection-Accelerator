# Create the Vivado project from repository-controlled sources and IP settings.
# Run from the repository root:
#   vivado -mode batch -source fpga/scripts/create_project.tcl

set script_dir [file dirname [file normalize [info script]]]
set repo_root  [file normalize [file join $script_dir ../..]]
set required_version "Vivado v2025.1"
set required_build "SW Build 6140274"
set installed_version [version]
if {[string first $required_version $installed_version] < 0 ||
    [string first $required_build $installed_version] < 0} {
    error "Gold rebuild requires Vivado 2025.1 SW Build 6140274; installed version is:\n$installed_version"
}
if {[info exists ::env(RADAR_BUILD_DIR)]} {
    set build_root [file normalize $::env(RADAR_BUILD_DIR)]
} else {
    set build_root [file join $repo_root build vivado]
}
set project_dir  [file join $build_root ZC702_RADAR]
set project_file [file join $project_dir ZC702_RADAR.xpr]

if {[file exists $project_file]} {
    error "Build project already exists: $project_file. Use a new RADAR_BUILD_DIR for a clean build."
}

file mkdir $build_root
create_project ZC702_RADAR $project_dir -part xc7z020clg484-1
set_property board_part xilinx.com:zc702:part0:1.4 [current_project]
set_property target_language Verilog [current_project]
set_property simulator_language Mixed [current_project]

set rtl_files [glob -nocomplain -directory [file join $repo_root fpga rtl] *.v]
if {[llength $rtl_files] == 0} {
    error "No RTL files found under fpga/rtl"
}
add_files -norecurse $rtl_files
add_files -fileset constrs_1 -norecurse [file join $repo_root fpga constraints CNN_top_core.xdc]
set simulation_files [list \
    [file join $repo_root fpga tb tb_fullpath_latency_aligned.sv] \
    [file join $repo_root fpga tb tb_output_voter.sv]]
add_files -fileset sim_1 -norecurse $simulation_files
set_property file_type SystemVerilog [get_files {tb_fullpath_latency_aligned.sv tb_output_voter.sv}]
set_property top CNN_top [get_filesets sources_1]
set_property top tb_fullpath_latency_aligned [get_filesets sim_1]

set ip_dir [file join $project_dir ip]
file mkdir $ip_dir

create_ip -name blk_mem_gen -vendor xilinx.com -library ip -version 8.4 \
    -module_name Weight_Rom -dir $ip_dir
set_property -dict [list \
    CONFIG.Memory_Type {Single_Port_ROM} \
    CONFIG.Write_Width_A {144} \
    CONFIG.Write_Depth_A {122} \
    CONFIG.Register_PortA_Output_of_Memory_Primitives {false} \
    CONFIG.Load_Init_File {true} \
    CONFIG.Coe_File [file join $repo_root fpga mem weights_all.coe]] \
    [get_ips Weight_Rom]

create_ip -name blk_mem_gen -vendor xilinx.com -library ip -version 8.4 \
    -module_name BN_Rom -dir $ip_dir
set_property -dict [list \
    CONFIG.Memory_Type {Single_Port_ROM} \
    CONFIG.Write_Width_A {15} \
    CONFIG.Write_Depth_A {157} \
    CONFIG.Register_PortA_Output_of_Memory_Primitives {false} \
    CONFIG.Load_Init_File {true} \
    CONFIG.Coe_File [file join $repo_root fpga mem BN_all.coe]] \
    [get_ips BN_Rom]

# Eight instances share this module.  The interface in CNN2D.v is 8 data bits
# and 10 address bits; 775 words cover the largest stored feature map.
create_ip -name blk_mem_gen -vendor xilinx.com -library ip -version 8.4 \
    -module_name PINGPONG_RAM -dir $ip_dir
set_property -dict [list \
    CONFIG.Memory_Type {Single_Port_RAM} \
    CONFIG.Write_Width_A {8} \
    CONFIG.Write_Depth_A {775} \
    CONFIG.Read_Width_A {8} \
    CONFIG.Register_PortA_Output_of_Memory_Primitives {false}] \
    [get_ips PINGPONG_RAM]

create_ip -name blk_mem_gen -vendor xilinx.com -library ip -version 8.4 \
    -module_name CONV1D_RAM -dir $ip_dir
set_property -dict [list \
    CONFIG.Memory_Type {Single_Port_RAM} \
    CONFIG.Write_Width_A {32} \
    CONFIG.Write_Depth_A {128} \
    CONFIG.Read_Width_A {32} \
    CONFIG.Register_PortA_Output_of_Memory_Primitives {false}] \
    [get_ips CONV1D_RAM]

create_ip -name clk_wiz -vendor xilinx.com -library ip -version 6.0 \
    -module_name clk_wiz_0 -dir $ip_dir
set_property -dict [list \
    CONFIG.PRIMITIVE {PLL} \
    CONFIG.PRIM_IN_FREQ {100.000} \
    CONFIG.CLKIN1_JITTER_PS {100.0} \
    CONFIG.CLKOUT1_REQUESTED_OUT_FREQ {100.000} \
    CONFIG.CLKOUT1_REQUESTED_PHASE {0.000} \
    CONFIG.CLKOUT1_REQUESTED_DUTY_CYCLE {50.000} \
    CONFIG.CLKOUT1_DRIVES {BUFG} \
    CONFIG.FEEDBACK_SOURCE {FDBK_AUTO} \
    CONFIG.USE_LOCKED {true} \
    CONFIG.USE_RESET {true} \
    CONFIG.RESET_TYPE {ACTIVE_HIGH}] \
    [get_ips clk_wiz_0]

generate_target all [get_ips]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1

set_property strategy Flow_PerfOptimized_high [get_runs synth_1]
set_property STEPS.SYNTH_DESIGN.ARGS.FLATTEN_HIERARCHY rebuilt [get_runs synth_1]
set_property STEPS.SYNTH_DESIGN.ARGS.RETIMING true [get_runs synth_1]
set_property strategy Performance_NetDelay_high [get_runs impl_1]
set_property STEPS.PHYS_OPT_DESIGN.ARGS.DIRECTIVE AggressiveExplore [get_runs impl_1]
set_property STEPS.POST_ROUTE_PHYS_OPT_DESIGN.IS_ENABLED true [get_runs impl_1]
set_property STEPS.POST_ROUTE_PHYS_OPT_DESIGN.ARGS.DIRECTIVE AggressiveExplore [get_runs impl_1]

puts "PROJECT_CREATED=$project_file"
close_project
