# Create a clean, physically separate CDD-only or CNN-only Vivado project.
# Required environment variables:
#   RADAR_STAGE       cdd or cnn
#   RADAR_BUILD_DIR   empty destination build directory

set script_dir [file dirname [file normalize [info script]]]
set repo_root  [file normalize [file join $script_dir ../..]]
set installed_version [version]
if {[string first "Vivado v2025.1" $installed_version] < 0 ||
    [string first "SW Build 6140274" $installed_version] < 0} {
    error "Gold stage rebuild requires Vivado 2025.1 SW Build 6140274; installed version is:\n$installed_version"
}

foreach required_var {RADAR_STAGE RADAR_BUILD_DIR} {
    if {![info exists ::env($required_var)] || $::env($required_var) eq ""} {
        error "Missing required environment variable $required_var"
    }
}

set stage [string tolower $::env(RADAR_STAGE)]
set build_root [file normalize $::env(RADAR_BUILD_DIR)]

if {$stage eq "cdd"} {
    set project_name ZC702_CDD_ONLY
    set top_name cdd_only_top
    set tb_name tb_cdd_only_latency
    set rtl_files [list \
        [file join $repo_root fpga rtl standalone cdd_only_top.v] \
        [file join $repo_root fpga rtl bdd.v] \
        [file join $repo_root fpga rtl frame_ctrl.v] \
        [file join $repo_root fpga rtl pixel_ctrl.v]]
    set tb_file [file join $repo_root fpga tb tb_cdd_only_latency.sv]
} elseif {$stage eq "cnn"} {
    set project_name ZC702_CNN_ONLY
    set top_name cnn_only_top
    set tb_name tb_cnn_only_latency
    set excluded [list CNN_top.v bdd.v frame_ctrl.v pixel_ctrl.v output_voter.v]
    set rtl_files [list [file join $repo_root fpga rtl standalone cnn_only_top.v]]
    foreach rtl [glob -nocomplain -directory [file join $repo_root fpga rtl] *.v] {
        if {[lsearch -exact $excluded [file tail $rtl]] < 0} {
            lappend rtl_files $rtl
        }
    }
    set tb_file [file join $repo_root fpga tb tb_cnn_only_latency.sv]
} else {
    error "RADAR_STAGE must be cdd or cnn, got '$stage'"
}

set project_dir  [file join $build_root $project_name]
set project_file [file join $project_dir ${project_name}.xpr]
if {[file exists $project_file]} {
    error "Build project already exists: $project_file"
}

file mkdir $build_root
create_project $project_name $project_dir -part xc7z020clg484-1
set_property board_part xilinx.com:zc702:part0:1.4 [current_project]
set_property target_language Verilog [current_project]
set_property simulator_language Mixed [current_project]

add_files -norecurse $rtl_files
add_files -fileset constrs_1 -norecurse [file join $repo_root fpga constraints CNN_top_core.xdc]
add_files -fileset sim_1 -norecurse $tb_file
set_property file_type SystemVerilog [get_files [file tail $tb_file]]
set_property top $top_name [get_filesets sources_1]
set_property top $tb_name [get_filesets sim_1]

set ip_dir [file join $project_dir ip]
file mkdir $ip_dir

if {$stage eq "cnn"} {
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
}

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

puts "STAGE_PROJECT_CREATED=$project_file"
puts "STAGE_SOURCE_FILES=[join $rtl_files {;}]"
close_project
exit 0
