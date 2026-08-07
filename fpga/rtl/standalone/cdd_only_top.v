`timescale 1ns / 1ps

// Standalone CDD/BDD implementation boundary used for the stage-only
// utilization, timing, and power report.  No CNN or voter RTL is included in
// this project's source file set.  The PLL is retained because this boundary
// represents an independently runnable 100-MHz ZC702 PL design.
module cdd_only_top #(
    parameter DATA_WIDTH = 8
) (
    input  wire                  clk,
    input  wire                  rst_n,
    input  wire [DATA_WIDTH-1:0] din,
    input  wire                  din_valid,
    output wire                  trigger_pulse
);

wire clk_sys;
wire pll_locked;

clk_wiz_0 u_clk_wiz_0 (
    .clk_out1 (clk_sys),
    .reset    (~rst_n),
    .locked   (pll_locked),
    .clk_in1  (clk)
);

wire pll_reset_n;
(* ASYNC_REG = "TRUE" *) reg [1:0] rst_sync;

assign pll_reset_n = rst_n && pll_locked;

always @(posedge clk_sys or negedge pll_reset_n) begin
    if (!pll_reset_n)
        rst_sync <= 2'b00;
    else
        rst_sync <= {rst_sync[0], 1'b1};
end

wire rst_n_sys = rst_sync[1];

bdd u_bdd (
    .clk           (clk_sys),
    .rst_n         (rst_n_sys),
    .raw_data      (din),
    .din_valid     (din_valid),
    .trigger_pluse (trigger_pulse)
);

endmodule
