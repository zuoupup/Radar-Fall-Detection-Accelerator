`timescale 1ns / 1ps

// Portable behavioral models used only by the open-source RTL regression.
// Vivado simulation and implementation use the generated AMD IP configured by
// fpga/scripts/create_project.tcl instead of these modules.

module clk_wiz_0 (
    output wire clk_out1,
    input  wire reset,
    output reg  locked,
    input  wire clk_in1
);
    integer lock_count;
    assign clk_out1 = clk_in1;
    initial begin
        locked = 1'b0;
        lock_count = 0;
    end
    always @(posedge clk_in1 or posedge reset) begin
        if (reset) begin
            locked <= 1'b0;
            lock_count <= 0;
        end else if (!locked) begin
            if (lock_count == 7)
                locked <= 1'b1;
            else
                lock_count <= lock_count + 1;
        end
    end
endmodule

module Weight_Rom (
    input  wire         clka,
    input  wire         ena,
    input  wire [6:0]   addra,
    output reg  [143:0] douta
);
    reg [143:0] memory [0:121];
    string memory_file;
    initial begin
        if (!$value$plusargs("WEIGHT_MEM=%s", memory_file))
            memory_file = "fpga/mem/weights_all.mem";
        $readmemh(memory_file, memory);
        douta = 144'd0;
    end
    always @(posedge clka)
        if (ena)
            douta <= memory[addra];
endmodule

module BN_Rom (
    input  wire        clka,
    input  wire        ena,
    input  wire [7:0]  addra,
    output reg  [14:0] douta
);
    reg [14:0] memory [0:156];
    string memory_file;
    initial begin
        if (!$value$plusargs("BN_MEM=%s", memory_file))
            memory_file = "fpga/mem/BN_all.mem";
        $readmemh(memory_file, memory);
        douta = 15'd0;
    end
    always @(posedge clka)
        if (ena)
            douta <= memory[addra];
endmodule

module PINGPONG_RAM (
    input  wire        clka,
    input  wire        ena,
    input  wire [0:0]  wea,
    input  wire [9:0]  addra,
    input  wire [7:0]  dina,
    output reg  [7:0]  douta
);
    reg [7:0] memory [0:774];
    integer index;
    initial begin
        douta = 8'd0;
        for (index = 0; index < 775; index = index + 1)
            memory[index] = 8'd0;
    end
    always @(posedge clka) begin
        if (ena) begin
            if (wea[0]) begin
                memory[addra] <= dina;
                douta <= dina;
            end else begin
                douta <= memory[addra];
            end
        end
    end
endmodule

module CONV1D_RAM (
    input  wire        clka,
    input  wire        ena,
    input  wire [0:0]  wea,
    input  wire [6:0]  addra,
    input  wire [31:0] dina,
    output reg  [31:0] douta
);
    reg [31:0] memory [0:127];
    integer index;
    initial begin
        douta = 32'd0;
        for (index = 0; index < 128; index = index + 1)
            memory[index] = 32'd0;
    end
    always @(posedge clka) begin
        if (ena) begin
            if (wea[0]) begin
                memory[addra] <= dina;
                douta <= dina;
            end else begin
                douta <= memory[addra];
            end
        end
    end
endmodule
