`timescale 1ns / 1ps

// Standalone Light-STNet implementation boundary used for the stage-only
// utilization, timing, and power report.  No CDD/BDD or voter RTL is included
// in this project's source file set.  cnn_start is an explicit external job
// control so the accelerator can be exercised without the first stage.
module cnn_only_top #(
    parameter DIN_WIDTH  = 8,
    parameter DOUT_WIDTH = 8
) (
    input  wire                  clk,
    input  wire                  rst_n,
    input  wire                  cnn_start,
    input  wire [DIN_WIDTH-1:0]  din,
    input  wire                  din_valid,
    output wire [DOUT_WIDTH-1:0] nn_score,
    output wire                  nn_score_valid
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

CNN2D u_CNN2D (
    .clk        (clk_sys),
    .rst_n      (rst_n_sys),
    .cnn_start  (cnn_start),
    .din        (din),
    .din_valid  (din_valid),
    .dout       (nn_score),
    .dout_valid (nn_score_valid)
);

endmodule
