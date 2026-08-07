`timescale 1ns / 1ps
module CNN_top#(
    parameter DIN_WIDTH     = 8,
    parameter DOUT_WIDTH    = 8
)
(
    input wire clk,
    input wire rst_n,

    input wire [DIN_WIDTH-1:0] din,
    input wire din_valid,

    output wire fall_alarm,
    output wire fall_alarm_valid
);

// Generate the 100-MHz accelerator clock with an on-chip PLL so that the
// implemented design and its power report include the clock-management block.
wire clk_sys;
wire pll_locked;

clk_wiz_0 u_clk_wiz_0 (
    .clk_out1 (clk_sys   ),
    .reset    (~rst_n    ),
    .locked   (pll_locked),
    .clk_in1  (clk       )
);

// Assert reset asynchronously when the external reset is active or the PLL
// loses lock; release it synchronously in the generated-clock domain.
wire pll_reset_n;
(* ASYNC_REG = "TRUE" *) reg [1:0] rst_sync;

assign pll_reset_n = rst_n && pll_locked;

always @(posedge clk_sys or negedge pll_reset_n) begin
    if (!pll_reset_n)
        rst_sync <= 2'b00;
    else
        rst_sync <= {rst_sync[0], 1'b1};
end

wire rst_n_sys;
assign rst_n_sys = rst_sync[1];

wire trigger_pluse;
reg cnn_start;
wire [DOUT_WIDTH-1:0] nn_score;
wire nn_score_valid;

// CDD examines the incoming window only while the NN engine is idle.  After a
// candidate window triggers Light-STNet, the same samples are replayed to the
// CNN datapath; masking din_valid here prevents that replay from being counted
// by CDD as a second 16-frame window.  CNN2D still receives the original
// din/din_valid signals below.
wire bdd_din_valid;
assign bdd_din_valid = din_valid && !cnn_start;

bdd u_bdd(
    .clk           (clk_sys       ),
    .rst_n         (rst_n_sys     ),
    .raw_data      (din           ),
    .din_valid     (bdd_din_valid ),
    .trigger_pluse (trigger_pluse )
);

always @(posedge clk_sys or negedge rst_n_sys) begin
    if(~rst_n_sys)begin
        cnn_start <= 1'b0;
    end
    else if(trigger_pluse) begin
        cnn_start <= 1'b1;
    end
    else if (nn_score_valid) begin
        cnn_start <= 1'b0;
    end
end

CNN2D u_CNN2D(
    .clk        (clk_sys    ),
    .rst_n      (rst_n_sys  ),
    .cnn_start  (cnn_start  ),
    .din        (din        ),
    .din_valid  (din_valid  ),
    .dout       (nn_score       ),
    .dout_valid (nn_score_valid )
);

output_voter #(
    .SCORE_WIDTH (DOUT_WIDTH)
) u_output_voter (
    .clk              (clk_sys          ),
    .rst_n            (rst_n_sys        ),
    .nn_score         (nn_score         ),
    .nn_score_valid   (nn_score_valid   ),
    .fall_alarm       (fall_alarm       ),
    .fall_alarm_valid (fall_alarm_valid )
);


endmodule
